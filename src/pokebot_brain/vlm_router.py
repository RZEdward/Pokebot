"""Layer 4 Tiered Bilingual VLM Brain Router (`vlm_router.py`).

Extends `pokebot_runtime.dialogue` (`PersonaProfile`, `LanguageMode`, `OpenAICompatibleLLMBackend`,
`RuleBasedBilingualBackend`) with:
  1. Automatic Tier Routing:
       Cloud Frontier VLM API (`l4_cloud_vlm_api` + online + !privacy)
       -> Local Onboard GGUF VLM (`l4_local_vlm_gguf`, e.g. Ollama Qwen2.5-3B / Gemma-3-4B)
       -> Offline Bilingual Rule + 3-Pillar Memory + Sandboxed Tool Engine (<1 ms, 100% offline!)
  2. Automatic recall from `PersistentMemoryStore` (spatial object locations & personal facts).
  3. Automatic bilingual EN + Mandarin + Pinyin responses for Ross's Mandarin practice!
"""

from __future__ import annotations

from dataclasses import dataclass
import base64
import io
from typing import Any

import numpy as np
from PIL import Image

from pokebot_brain.memory_store import PersistentMemoryStore
from pokebot_brain.web_tools import WebToolRegistry
from pokebot_runtime.action_chainer import ChainStep
from pokebot_runtime.audio_pipeline import normalize_bilingual_singlish
from pokebot_runtime.capabilities import CapabilityRegistry
from pokebot_runtime.dialogue import (
    BilingualLine,
    DialogueReply,
    DialogueTurn,
    LanguageMode,
    OpenAICompatibleLLMBackend,
    PersonaProfile,
    RuleBasedBilingualBackend,
)


@dataclass(frozen=True)
class BrainResponse:
    reply: DialogueReply
    tier_used: str  # cloud_vlm | local_gguf_vlm | memory_tool_offline | rule_offline
    recalled_memories: tuple[str, ...] = ()
    tool_invoked: str | None = None
    proposed_skill: str | None = None


class VLMBrainRouter:
    """Layer 4 companion brain routing across Cloud VLM, Local GGUF, Memory, and Offline Rules."""

    def __init__(
        self,
        capabilities: CapabilityRegistry,
        *,
        persona: PersonaProfile | None = None,
        memory: PersistentMemoryStore | None = None,
        tools: WebToolRegistry | None = None,
        local_vlm_url: str = "http://127.0.0.1:11434/v1/chat/completions",
        local_vlm_model: str = "qwen2.5:3b",
        cloud_vlm_url: str = "",
        cloud_vlm_model: str = "gemini-2.5-flash",
    ) -> None:
        self.capabilities = capabilities
        self.persona = persona or PersonaProfile.default_hitmonlee()
        self.memory = memory
        self.tools = tools or WebToolRegistry(capabilities)
        self.rule_backend = RuleBasedBilingualBackend()
        self.local_backend = OpenAICompatibleLLMBackend(base_url=local_vlm_url, model=local_vlm_model, timeout_s=3.5)
        self.cloud_backend = (
            OpenAICompatibleLLMBackend(base_url=cloud_vlm_url, model=cloud_vlm_model, timeout_s=5.0)
            if cloud_vlm_url
            else None
        )
        self.history: list[DialogueTurn] = []

    def respond(
        self,
        user_text: str,
        *,
        language: LanguageMode = LanguageMode.BILINGUAL,
        is_online: bool = True,
        context: dict[str, Any] | None = None,
    ) -> BrainResponse:
        low = user_text.lower().strip()
        recalled: list[str] = []
        ctx = dict(context or {})

        # 1. Check 3-pillar persistent memory first (object locations & episodic facts)
        if self.memory is not None:
            for obj_key in ("bottle", "water_bottle", "keys", "mug", "charger"):
                if obj_key in low and any(w in low for w in ("where", "find", "在哪", "找")):
                    rec = self.memory.find_object(obj_key)
                    if rec is not None:
                        line = BilingualLine(
                            en=f"I remember your {rec.object_name} is in the {rec.room_id}.",
                            zh=f"我记得你的{rec.object_name}在{rec.room_id}。",
                            pinyin=f"Wǒ jì de nǐ de {rec.object_name} zài {rec.room_id}.",
                        )
                        return self._finalize(
                            user_text,
                            DialogueReply(line.render(language), line.en, line.zh, line.pinyin, language, "memory_spatial"),
                            tier="memory_tool_offline",
                            recalled=(f"{rec.object_name}@{rec.room_id}",),
                        )
            hits = self.memory.recall_episodic(user_text, top_k=3)
            recalled = [h.content for h in hits]
            if recalled:
                ctx["recalled_memories"] = recalled

        # 2. Check sandboxed research / morning-briefing tools (weather, MRT, timer)
        if any(k in low for k in ("weather", "天气", "rain", "briefing", "早报")):
            tr = self.tools.call_tool("weather_singapore", is_online=is_online, allow_sim_mock=True)
            line = BilingualLine(en=tr.summary_en, zh=tr.summary_zh)
            return self._finalize(
                user_text,
                DialogueReply(line.render(language), line.en, line.zh, "", language, "web_tool"),
                tier="memory_tool_offline" if not tr.used_live_network else "cloud_vlm",
                recalled=tuple(recalled),
                tool_invoked="weather_singapore",
            )
        if any(k in low for k in ("mrt", "train", "地铁")):
            tr = self.tools.call_tool("mrt_status", is_online=is_online, allow_sim_mock=True)
            line = BilingualLine(en=tr.summary_en, zh=tr.summary_zh)
            return self._finalize(
                user_text,
                DialogueReply(line.render(language), line.en, line.zh, "", language, "web_tool"),
                tier="memory_tool_offline" if not tr.used_live_network else "cloud_vlm",
                recalled=tuple(recalled),
                tool_invoked="mrt_status",
            )

        # 3. Tiered VLM Selection (Cloud VLM -> Local GGUF VLM -> Deterministic Bilingual Rule Fallback)
        if (
            self.cloud_backend is not None
            and is_online
            and self.capabilities.is_enabled("l4_cloud_vlm_api")
        ):
            rep = self.cloud_backend.generate(
                persona=self.persona, history=self.history, user_text=user_text, language=language, context=ctx
            )
            return self._finalize(user_text, rep, tier="cloud_vlm", recalled=tuple(recalled))

        if self.capabilities.is_enabled("l4_local_vlm_gguf"):
            rep = self.local_backend.generate(
                persona=self.persona, history=self.history, user_text=user_text, language=language, context=ctx
            )
            return self._finalize(user_text, rep, tier="local_gguf_vlm", recalled=tuple(recalled))

        # 4. Guaranteed <1 ms Offline Rule Fallback (never hangs, works in elevators & privacy mode!)
        rep = self.rule_backend.generate(
            persona=self.persona, history=self.history, user_text=user_text, language=language, context=ctx
        )
        return self._finalize(user_text, rep, tier="rule_offline", recalled=tuple(recalled))

    def encode_camera_frame_for_vlm(self, frame_rgb: np.ndarray) -> str | None:
        """Encode live MuJoCo/camera RGB frame to base64 JPEG for VLM — returns None in Privacy Mode!"""
        if self.capabilities.privacy_mode:
            return None
        buf = io.BytesIO()
        Image.fromarray(np.asarray(frame_rgb, dtype=np.uint8)).save(buf, format="JPEG", quality=82)
        return base64.b64encode(buf.getvalue()).decode("ascii")

    def plan_mission_steps(self, instruction: str) -> list[ChainStep]:
        """Parse natural EN / Mandarin / Singlish compound instructions into typed `ChainStep`s."""
        norm = normalize_bilingual_singlish(instruction).lower()
        steps: list[ChainStep] = []
        room: str | None = None
        if "study_desk" in norm or "desk" in norm:
            room = "study_desk"
        elif "kitchen" in norm:
            room = "kitchen"
        elif "bathroom" in norm:
            room = "bathroom"
        elif "bedroom" in norm:
            room = "master_bedroom"
        elif "dock" in norm:
            room = "charging_dock"

        if room is not None and any(w in norm for w in ("go", "walk", "head", "nav", "去")):
            steps.append(ChainStep(f"nav_{room}", "walk_omni", target_room=room, vx_mps=0.45))
        if "torch" in norm or "手电" in norm:
            steps.append(ChainStep("torch_on", "torch_on", target_room=room))
        if "inspect" in norm or "bottle" in norm:
            steps.append(ChainStep("wrist_inspect", "wrist_inspect", target_room=room))
        if "wave" in norm or "挥手" in norm:
            steps.append(ChainStep("wave", "wave", target_room=room))
        if "guard" in norm or "防御" in norm:
            steps.append(ChainStep("guard", "guard", target_room=room))
        if "battery" in norm or "电量" in norm or "report" in norm:
            steps.append(ChainStep("report_battery", "report_battery", target_room=room))
        return steps

    def _finalize(
        self,
        user_text: str,
        reply: DialogueReply,
        *,
        tier: str,
        recalled: tuple[str, ...] = (),
        tool_invoked: str | None = None,
    ) -> BrainResponse:
        self.history.append(DialogueTurn("user", user_text))
        self.history.append(DialogueTurn("assistant", reply.text))
        if len(self.history) > 24:
            self.history = self.history[-24:]
        return BrainResponse(
            reply=reply,
            tier_used=tier,
            recalled_memories=recalled,
            tool_invoked=tool_invoked,
        )

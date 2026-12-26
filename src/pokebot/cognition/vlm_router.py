"""Layer 4 Tiered Bilingual VLM Brain Router (`vlm_router.py`).

Extends `pokebot.hri.dialogue` with:
  1. Automatic Tier Routing:
       Cloud Frontier VLM API (`l4_cloud_vlm_api` + online + !privacy + env/configured URL)
       -> Local Onboard GGUF VLM (`l4_local_vlm_gguf`, e.g. Ollama Qwen2.5-3B / Gemma-3-4B)
       -> Offline Bilingual Rule + 3-Pillar Memory + Sandboxed Tool Engine (<1 ms, 100% offline!)
  2. Longest-key-first spatial object recall (`water_bottle` checked BEFORE `bottle`!) + automatic
     episodic memory capture (`"remember ..."` / `"记住..."`).
  3. True multimodal VLM image encoding (`camera_frame_rgb` -> `image_data_url`, hard-muted in Privacy Mode)
     and honest `tier_used` reporting (never claims `cloud_vlm`/`local_gguf_vlm` if fallback ran!).
  4. Multi-room natural-language mission planning (`plan_mission_steps`).
"""

from __future__ import annotations

import base64
import io
import os
from dataclasses import dataclass
from typing import Any

import numpy as np
from PIL import Image

from pokebot.cognition.memory_store import PersistentMemoryStore
from pokebot.cognition.web_tools import WebToolRegistry
from pokebot.autonomy.action_chainer import ChainStep
from pokebot.hri.audio_pipeline import normalize_bilingual_singlish
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.hri.dialogue import (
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
        cloud_vlm_api_key: str | None = None,
    ) -> None:
        self.capabilities = capabilities
        self.persona = persona or PersonaProfile.default_hitmonlee()
        self.memory = memory
        self.tools = tools or WebToolRegistry(capabilities)
        self.rule_backend = RuleBasedBilingualBackend()
        self.local_backend = OpenAICompatibleLLMBackend(
            base_url=local_vlm_url,
            model=local_vlm_model,
            timeout_s=3.5,
            capabilities=capabilities,
            required_capability="l4_local_vlm_gguf",
        )
        eff_cloud_url = cloud_vlm_url or os.environ.get("POKEBOT_CLOUD_VLM_URL", "").strip()
        eff_cloud_key = cloud_vlm_api_key or os.environ.get("POKEBOT_CLOUD_VLM_API_KEY", "").strip() or None
        self.cloud_backend = (
            OpenAICompatibleLLMBackend(
                base_url=eff_cloud_url,
                model=cloud_vlm_model,
                api_key=eff_cloud_key,
                timeout_s=5.0,
                capabilities=capabilities,
                required_capability="l4_cloud_vlm_api",
            )
            if eff_cloud_url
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
        camera_frame_rgb: np.ndarray | None = None,
        allow_tool_sim_mock: bool = False,
        caller_role: str = "owner",
    ) -> BrainResponse:
        low = user_text.lower().strip()
        recalled: list[str] = []
        ctx = dict(context or {})

        # 1. Owner-only 3-pillar persistent memory (guests cannot read private apartment memories!)
        if self.memory is not None and caller_role == "owner" and self.capabilities.is_enabled("l4_persistent_memory"):
            # Explicit owner memory write ("remember that ..." / "记住...")
            if low.startswith("remember ") or user_text.strip().startswith("记住"):
                self.memory.add_episodic_memory("owner_note", user_text.strip(), importance=0.85)
                line = BilingualLine(
                    en="Got it — saved privately to my onboard memory.",
                    zh="好的，我已安全记在本地记忆里。",
                    pinyin="Hǎo de, wǒ yǐ ānquán jì zài běndì jìyì lǐ.",
                )
                return self._finalize(
                    user_text,
                    DialogueReply(line.render(language), line.en, line.zh, line.pinyin, language, "memory_write"),
                    tier="memory_tool_offline",
                )

            # Longest-key-first spatial recall (`water_bottle` matched BEFORE `bottle`!)
            spatial_aliases: tuple[tuple[str, str], ...] = (
                ("water bottle", "water_bottle"),
                ("water_bottle", "water_bottle"),
                ("水瓶", "water_bottle"),
                ("bottle", "bottle"),
                ("keys", "keys"),
                ("钥匙", "keys"),
                ("mug", "mug"),
                ("charger", "charger"),
            )
            if any(w in low for w in ("where", "find", "在哪", "找")):
                matched_rec = None
                for phrase, obj_key in spatial_aliases:
                    if phrase in low:
                        matched_rec = self.memory.find_object(obj_key) or (
                            self.memory.find_object("water_bottle") if obj_key == "bottle" else None
                        )
                        if matched_rec is not None:
                            break
                if matched_rec is None:
                    # Dynamic recall for ANY object stored in SQLite memory (e.g., sunglasses, backpack, etc.)
                    for rec in self.memory.list_objects():
                        spaced = rec.object_name.replace("_", " ")
                        if rec.object_name in low or spaced in low:
                            matched_rec = rec
                            break
                if matched_rec is not None:
                    line = BilingualLine(
                        en=f"I remember your {matched_rec.object_name} is in the {matched_rec.room_id}.",
                        zh=f"我记得你的{matched_rec.object_name}在{matched_rec.room_id}。",
                        pinyin=f"Wǒ jì de nǐ de {matched_rec.object_name} zài {matched_rec.room_id}.",
                    )
                    return self._finalize(
                        user_text,
                        DialogueReply(line.render(language), line.en, line.zh, line.pinyin, language, "memory_spatial"),
                        tier="memory_tool_offline",
                        recalled=(f"{matched_rec.object_name}@{matched_rec.room_id}",),
                    )

            hits = self.memory.recall_episodic(user_text, top_k=3)
            recalled = [h.content for h in hits]
            if recalled:
                ctx["recalled_memories"] = recalled

        # 2. Sandboxed research / morning-briefing tools (strictly fail-closed unless enabled or explicit sim mock!)
        if any(k in low for k in ("weather", "天气", "rain", "briefing", "早报")):
            tr = self.tools.call_tool("weather_singapore", is_online=is_online, allow_sim_mock=allow_tool_sim_mock)
            line = BilingualLine(en=tr.summary_en, zh=tr.summary_zh)
            return self._finalize(
                user_text,
                DialogueReply(line.render(language), line.en, line.zh, "", language, "web_tool"),
                tier="cloud_vlm" if tr.used_live_network else "memory_tool_offline",
                recalled=tuple(recalled),
                tool_invoked="weather_singapore",
            )
        if any(k in low for k in ("mrt", "train", "地铁")):
            tr = self.tools.call_tool("mrt_status", is_online=is_online, allow_sim_mock=allow_tool_sim_mock)
            line = BilingualLine(en=tr.summary_en, zh=tr.summary_zh)
            return self._finalize(
                user_text,
                DialogueReply(line.render(language), line.en, line.zh, "", language, "web_tool"),
                tier="cloud_vlm" if tr.used_live_network else "memory_tool_offline",
                recalled=tuple(recalled),
                tool_invoked="mrt_status",
            )

        # Optional multimodal image data URL (strictly None in Privacy Mode!)
        img_url: str | None = None
        if camera_frame_rgb is not None:
            b64 = self.encode_camera_frame_for_vlm(camera_frame_rgb)
            if b64 is not None:
                img_url = f"data:image/jpeg;base64,{b64}"

        # 3. Tiered VLM Selection (honest tier_used reporting if remote falls back to rules!)
        if (
            self.cloud_backend is not None
            and is_online
            and (not self.capabilities.privacy_mode)
            and self.capabilities.is_enabled("l4_cloud_vlm_api")
        ):
            rep = self.cloud_backend.generate(
                persona=self.persona, history=self.history, user_text=user_text, language=language, context=ctx, image_data_url=img_url
            )
            eff_tier = "cloud_vlm" if rep.backend_name.startswith("openai_compatible_llm") else "rule_offline"
            return self._finalize(user_text, rep, tier=eff_tier, recalled=tuple(recalled))

        if (not self.capabilities.privacy_mode) and self.capabilities.is_enabled("l4_local_vlm_gguf"):
            rep = self.local_backend.generate(
                persona=self.persona, history=self.history, user_text=user_text, language=language, context=ctx, image_data_url=img_url
            )
            eff_tier = "local_gguf_vlm" if rep.backend_name.startswith("openai_compatible_llm") else "rule_offline"
            return self._finalize(user_text, rep, tier=eff_tier, recalled=tuple(recalled))

        # 4. Guaranteed <1 ms Offline Rule Fallback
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
        """Parse natural EN / Mandarin / Singlish compound instructions (including multi-room) into typed `ChainStep`s."""
        norm = normalize_bilingual_singlish(instruction).lower()
        steps: list[ChainStep] = []
        room_tokens = (
            ("study_desk", ("study_desk", "desk")),
            ("kitchen", ("kitchen",)),
            ("bathroom", ("bathroom",)),
            ("master_bedroom", ("master_bedroom", "bedroom")),
            ("charging_dock", ("dock", "charging_dock")),
        )
        found_rooms: list[tuple[int, str]] = []
        for canonical, aliases in room_tokens:
            for al in aliases:
                pos = norm.find(al)
                if pos >= 0:
                    found_rooms.append((pos, canonical))
                    break
        found_rooms.sort(key=lambda x: x[0])

        last_room: str | None = None
        if found_rooms and any(w in norm for w in ("go", "walk", "head", "nav", "去")):
            for _, rm in found_rooms:
                steps.append(ChainStep(f"nav_{rm}", "walk_omni", target_room=rm, vx_mps=0.45))
                last_room = rm
        elif found_rooms:
            last_room = found_rooms[-1][1]

        if "torch" in norm or "手电" in norm:
            steps.append(ChainStep("torch_on", "torch_on", target_room=last_room))
        if "inspect" in norm or "bottle" in norm:
            steps.append(ChainStep("wrist_inspect", "wrist_inspect", target_room=last_room))
        if "wave" in norm or "挥手" in norm:
            steps.append(ChainStep("wave", "wave", target_room=last_room))
        if "guard" in norm or "防御" in norm:
            steps.append(ChainStep("guard", "guard", target_room=last_room))
        if "battery" in norm or "电量" in norm or "report" in norm:
            steps.append(ChainStep("report_battery", "report_battery", target_room=last_room))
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

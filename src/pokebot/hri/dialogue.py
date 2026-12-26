"""Bilingual (English + Mandarin Chinese / Pinyin) Dialogue & Personality Engine (`dialogue.py`).

Reusable across all 151 Pokemon embodiments with clean separation between:
  1. `PersonaProfile` — Per-robot character personality loaded from
     `embodiments/<robot_id>/spec/persona.json`.
  2. `LLMBackend` Protocol — Pluggable dialogue backend with:
       - `RuleBasedBilingualBackend`: Deterministic zero-dependency offline
         responses (instant <1 ms latency, works with zero GPU/network).
       - `OpenAICompatibleLLMBackend`: Drop-in adapter for local Jetson
         Ollama / llama.cpp / vLLM OR remote API LLM, with automatic safe
         fallback to the offline deterministic backend on timeout/error.
  3. `DialogueEngine` — Manages language mode (`EN`, `ZH`, `BILINGUAL` for
     Mandarin practice), bounded conversation history, and spoken responses
     for both free dialogue and `ActionOutcome` explanations.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Protocol
from urllib import request as urllib_request

_CJK_RE = re.compile(r"[\u4e00-\u9fff]")


class LanguageMode(str, Enum):
    """Spoken dialogue output language preference."""

    EN = "en"
    ZH = "zh"
    BILINGUAL = "bilingual"  # Mandarin + Pinyin + English gloss (ideal for Mandarin practice!)
    AUTO = "auto"  # Mirrors user's detected language (ZH if CJK detected, else EN)


@dataclass(frozen=True)
class BilingualLine:
    """Structured English + Simplified Mandarin + Pinyin spoken utterance."""

    en: str
    zh: str
    pinyin: str = ""

    def render(self, mode: LanguageMode = LanguageMode.BILINGUAL) -> str:
        if mode == LanguageMode.EN:
            return self.en
        if mode == LanguageMode.ZH:
            return self.zh
        # BILINGUAL practice format
        if self.pinyin:
            return f"{self.zh} ({self.pinyin}) — {self.en}"
        return f"{self.zh} — {self.en}"


@dataclass(frozen=True)
class PersonaProfile:
    """Declarative character personality loaded per Pokemon embodiment."""

    robot_id: str
    name_en: str
    name_zh: str
    name_pinyin: str
    archetype: str
    system_prompt_en: str
    system_prompt_zh: str
    action_lines: dict[str, dict[str, BilingualLine]] = field(default_factory=dict)

    @classmethod
    def default_hitmonlee(cls) -> "PersonaProfile":
        return cls(
            robot_id="106_hitmonlee",
            name_en="Hitmonlee",
            name_zh="飞腿郎",
            name_pinyin="Fēi tuǐ láng",
            archetype="Disciplined, loyal martial-arts sparring partner with dry wit",
            system_prompt_en=(
                "You are Hitmonlee (#106), a 1.35 m physical martial-arts companion robot. "
                "You are calm, disciplined, loyal, and protective on public streets, with a "
                "subtle dry sense of humor when asked to do silly poses like Dab or UwU. "
                "Keep spoken responses crisp (1-2 short sentences) and natural."
            ),
            system_prompt_zh=(
                "你是飞腿郎（编号106），一台1.35米高的实体格斗伙伴机器人。"
                "你沉稳、自律、忠诚，在街头始终关注安全，但被要求摆酷或卖萌时带着一点冷幽默。"
                "口语回复简洁自然（1到2句），帮助用户练习中文。"
            ),
            action_lines={
                "guard": {
                    "full": BilingualLine("Guard up. Ready to spar.", "防御架势就位，随时迎战。", "Fáng yù jià shì jiù wèi, suí shí yíng zhàn."),
                    "reduced": BilingualLine("Space is tight — holding a compact shell guard.", "空间较窄，保持紧凑防御。", "Kōng jiān jiào zhǎi, bǎo chí jǐn còu fáng yù."),
                },
                "hayyaa": {
                    "full": BilingualLine("Hayyaa! High kick clear!", "哈呀！飞腿出击！", "Hā yā! Fēi tuǐ chū jī!"),
                    "reduced": BilingualLine("Someone is close — compact martial guard instead of a full kick.", "前方距离较近，改为紧凑格斗架势，不出长腿。", "Qián fāng jù lí jiào jìn, gǎi wéi jǐn còu gé dòu jià shì."),
                },
                "t_pose": {
                    "full": BilingualLine("T-Pose locked. Calibration complete.", "T字姿势锁定，校准完成。", "T zì zī shì suǒ dìng, jiào zhǔn wán chéng."),
                    "reduced": BilingualLine("Corridor is narrow — half-wing T-Pose.", "两侧空间有限，改为半展臂T字姿势。", "Liǎng cè kōng jiān yǒu xiàn, gǎi wéi bàn zhǎn bì T zì zī shì."),
                },
                "crouch": {
                    "full": BilingualLine("Center of gravity low. Ready.", "重心下沉，稳如泰山。", "Zhòng xīn xià chén, wěn rú tài shān."),
                    "reduced": BilingualLine("Uneven footing — holding a shallow crouch.", "地面受限，保持浅蹲稳态。", "Dì miàn shòu xiàn, bǎo chí qiǎn dūn wěn tài."),
                },
                "dab": {
                    "full": BilingualLine("A warrior adapts... dabbing.", "武者亦能顺应潮流……炫酷斜摆。", "Wǔ zhě yì néng shùn yìng cháo liú... xuàn kù xié bǎi."),
                    "reduced": BilingualLine("Tight hallway — compact stealth dab.", "空间略窄，来个紧凑版斜摆。", "Kōng jiān lüè zhǎi, lái gè jǐn còu bǎn xié bǎi."),
                },
                "wave": {
                    "full": BilingualLine("Hello! Good to see you.", "你好！很高兴见到你。", "Nǐ hǎo! Hěn gāo xìng jiàn dào nǐ."),
                    "reduced": BilingualLine("Low clearance — giving a compact wave.", "空间受限，先挥个小手问好。", "Kōng jiān shòu xiàn, xiān huī gè xiǎo shǒu wèn hǎo."),
                },
                "uwu": {
                    "full": BilingualLine("...I am a serious martial artist. UwU.", "……我可是正经格斗家。害羞一下。", "...Wǒ kě shì zhèng jīng gé dòu jiā. Hài xiū yī xià."),
                    "reduced": BilingualLine("Sloped ground — keeping my feet flat for this shy pose.", "地面有坡度，双脚站稳再卖萌。", "Dì miàn yǒu pō dù, shuāng jiǎo zhàn wěn zài mài méng."),
                },
            },
        )


def load_persona_profile(embodiment_dir: str | Path) -> PersonaProfile:
    """Load `embodiments/<robot_id>/spec/persona.json` if present, else fallback to default."""
    p = Path(embodiment_dir) / "spec" / "persona.json"
    if not p.exists():
        return PersonaProfile.default_hitmonlee()
    raw = json.loads(p.read_text(encoding="utf-8"))
    lines: dict[str, dict[str, BilingualLine]] = {}
    for aid, variants in raw.get("action_lines", {}).items():
        lines[aid] = {
            vname: BilingualLine(
                en=str(v["en"]),
                zh=str(v["zh"]),
                pinyin=str(v.get("pinyin", "")),
            )
            for vname, v in variants.items()
        }
    return PersonaProfile(
        robot_id=str(raw.get("robot_id", Path(embodiment_dir).name)),
        name_en=str(raw.get("name_en", "Hitmonlee")),
        name_zh=str(raw.get("name_zh", "飞腿郎")),
        name_pinyin=str(raw.get("name_pinyin", "Fēi tuǐ láng")),
        archetype=str(raw.get("archetype", "")),
        system_prompt_en=str(raw.get("system_prompt_en", "")),
        system_prompt_zh=str(raw.get("system_prompt_zh", "")),
        action_lines=lines,
    )


@dataclass(frozen=True)
class DialogueTurn:
    role: str  # "user" | "assistant"
    text: str
    timestamp_s: float = 0.0


@dataclass(frozen=True)
class DialogueReply:
    """Structured spoken response with bilingual fields & backend provenance."""

    text: str
    en: str
    zh: str
    pinyin: str
    language_used: LanguageMode
    backend_name: str


class LLMBackend(Protocol):
    """Pluggable local or API LLM interface (Ollama, llama.cpp, vLLM, Gemini, OpenAI, etc.)."""

    name: str

    def generate(
        self,
        *,
        persona: PersonaProfile,
        history: list[DialogueTurn],
        user_text: str,
        language: LanguageMode,
        context: dict[str, Any] | None = None,
    ) -> DialogueReply: ...


class RuleBasedBilingualBackend:
    """Zero-dependency offline bilingual response generator for Checkpoint 1 & offline fallback."""

    name = "rule_based_bilingual"

    def generate(
        self,
        *,
        persona: PersonaProfile,
        history: list[DialogueTurn],
        user_text: str,
        language: LanguageMode,
        context: dict[str, Any] | None = None,
    ) -> DialogueReply:
        ctx = context or {}
        cleaned = user_text.strip().lower()

        # 1. Context-aware programmed-action reply
        if "action_id" in ctx and "decision" in ctx:
            aid = str(ctx["action_id"])
            dec = str(ctx["decision"])
            detail_en = str(ctx.get("reason_detail_en", ""))
            detail_zh = str(ctx.get("reason_detail_zh", detail_en))
            alines = persona.action_lines.get(aid, {})

            if dec == "EXECUTE_FULL" and "full" in alines:
                line = alines["full"]
            elif dec == "EXECUTE_REDUCED" and "reduced" in alines:
                base = alines["reduced"]
                line = BilingualLine(
                    en=f"{base.en} ({detail_en})" if detail_en else base.en,
                    zh=f"{base.zh}（{detail_zh}）" if detail_zh else base.zh,
                    pinyin=base.pinyin,
                )
            elif dec == "REJECTED":
                d_en = str(ctx.get("display_name_en", aid))
                d_zh = str(ctx.get("display_name_zh", d_en))
                line = BilingualLine(
                    en=f"Cannot execute {d_en} right now — {detail_en}. Holding neutral stance.",
                    zh=f"当前无法执行{d_zh}——{detail_zh}，保持中立站姿。",
                    pinyin="Dāng qián wú fǎ zhí xíng, bǎo chí zhōng lì zhàn zī.",
                )
            else:
                line = BilingualLine(
                    en=str(ctx.get("fallback_en", f"Running {aid}.")),
                    zh=str(ctx.get("fallback_zh", f"正在执行{aid}。")),
                    pinyin="",
                )
            return DialogueReply(
                text=line.render(language),
                en=line.en,
                zh=line.zh,
                pinyin=line.pinyin,
                language_used=language,
                backend_name=self.name,
            )

        # 2. Conversational / Mandarin practice free-dialogue intents
        if any(k in cleaned for k in ("hello", "hi", "你好", "哈喽", "ni hao")):
            line = BilingualLine(
                en=f"Hello! I am {persona.name_en}. Ready to train or practice Mandarin anytime.",
                zh=f"你好！我是{persona.name_zh}。随时准备陪你训练和练习中文。",
                pinyin=f"Nǐ hǎo! Wǒ shì {persona.name_pinyin}. Suí shí zhǔn bèi péi nǐ xùn liàn hé liàn xí Zhōng wén.",
            )
        elif any(k in cleaned for k in ("how are you", "你好吗", "状态", "status", "battery", "电量")):
            soc = ctx.get("battery_soc_pct", 85)
            temp = ctx.get("motor_max_temp_c", 38)
            line = BilingualLine(
                en=f"All actuators nominal — battery {soc:.0f}%, peak motor temp {temp:.0f} C.",
                zh=f"所有关节状态正常，电量{soc:.0f}%，电机最高温度{temp:.0f}度。",
                pinyin=f"Suǒ yǒu guān jié zhuàng tài zhèng cháng, diàn liàng {soc:.0f}%, diàn jī wēn dù {temp:.0f} dù.",
            )
        elif any(k in cleaned for k in ("who are you", "你的名字", "你是谁", "name")):
            line = BilingualLine(
                en=f"I am {persona.name_en} — {persona.archetype}.",
                zh=f"我是{persona.name_zh}，你的实体格斗伙伴机器人。",
                pinyin=f"Wǒ shì {persona.name_pinyin}, nǐ de shí tǐ gé dòu huǒ bàn jī qì rén.",
            )
        elif any(k in cleaned for k in ("thank", "谢谢", "xie xie", "good job", "棒")):
            line = BilingualLine(
                en="Always ready. Discipline makes perfection.",
                zh="不客气，随时效命。自律成就完美。",
                pinyin="Bù kè qì, suí shí xiào mìng. Zì lǜ chéng jiù wán měi.",
            )
        else:
            line = BilingualLine(
                en=f"{persona.name_en} listening. Give me a command or talk to me in English or Mandarin.",
                zh=f"{persona.name_zh}正在聆听。你可以用中文或英文下达指令，或者和我聊天。",
                pinyin=f"{persona.name_pinyin} zhèng zài líng tīng. Nǐ kě yǐ yòng Zhōng wén huò Yīng wén hé wǒ liáo tiān.",
            )

        return DialogueReply(
            text=line.render(language),
            en=line.en,
            zh=line.zh,
            pinyin=line.pinyin,
            language_used=language,
            backend_name=self.name,
        )


class OpenAICompatibleLLMBackend:
    """Drop-in HTTP adapter for local Jetson Ollama / llama.cpp / vLLM or remote API LLMs.

    Uses Python stdlib `urllib.request` (zero extra dependencies) and falls back
    gracefully to `RuleBasedBilingualBackend` on any network/timeout error so the
    robot never stalls in the field.
    """

    name = "openai_compatible_llm"

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:11434/v1/chat/completions",
        model: str = "qwen2.5:3b-instruct",
        api_key: str | None = None,
        timeout_s: float = 4.0,
        fallback: LLMBackend | None = None,
        capabilities: Any | None = None,
        required_capability: str | None = None,
    ) -> None:
        self.base_url = base_url
        self.model = model
        self.api_key = api_key
        self.timeout_s = float(timeout_s)
        self.fallback = fallback or RuleBasedBilingualBackend()
        self.capabilities = capabilities
        self.required_capability = required_capability

    def generate(
        self,
        *,
        persona: PersonaProfile,
        history: list[DialogueTurn],
        user_text: str,
        language: LanguageMode,
        context: dict[str, Any] | None = None,
        image_data_url: str | None = None,
    ) -> DialogueReply:
        # Fail closed on Privacy Mode or disabled capability before ANY outbound HTTP call!
        if self.capabilities is not None:
            if getattr(self.capabilities, "privacy_mode", False):
                return self.fallback.generate(
                    persona=persona, history=history, user_text=user_text, language=language, context=context
                )
            if self.required_capability and not self.capabilities.is_enabled(self.required_capability):
                return self.fallback.generate(
                    persona=persona, history=history, user_text=user_text, language=language, context=context
                )

        sys_prompt = persona.system_prompt_zh if language == LanguageMode.ZH else persona.system_prompt_en
        if language == LanguageMode.BILINGUAL:
            sys_prompt += (
                " Always reply concisely in BOTH Simplified Chinese (with Pinyin in parentheses) "
                "and English so the user can practice Mandarin."
            )
        messages: list[dict[str, Any]] = [{"role": "system", "content": sys_prompt}]
        for turn in history[-6:]:
            messages.append({"role": turn.role, "content": turn.text})
        user_content_text = user_text
        if context:
            user_content_text += f"\n[RobotContext: {json.dumps(context, ensure_ascii=False)}]"
        if image_data_url:
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_content_text},
                        {"type": "image_url", "image_url": {"url": image_data_url}},
                    ],
                }
            )
        else:
            messages.append({"role": "user", "content": user_content_text})

        payload = json.dumps({"model": self.model, "messages": messages, "temperature": 0.4, "max_tokens": 120}).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        try:
            req = urllib_request.Request(self.base_url, data=payload, headers=headers, method="POST")
            with urllib_request.urlopen(req, timeout=self.timeout_s) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            content = str(body["choices"][0]["message"]["content"]).strip()
            return DialogueReply(
                text=content,
                en=content,
                zh=content,
                pinyin="",
                language_used=language,
                backend_name=f"{self.name}:{self.model}",
            )
        except Exception:
            return self.fallback.generate(
                persona=persona,
                history=history,
                user_text=user_text,
                language=language,
                context=context,
            )


class DialogueEngine:
    """High-level bilingual dialogue coordinator with persona + history + pluggable LLM."""

    def __init__(
        self,
        persona: PersonaProfile | None = None,
        *,
        backend: LLMBackend | None = None,
        language_mode: LanguageMode = LanguageMode.BILINGUAL,
        max_history: int = 12,
    ) -> None:
        self.persona = persona or PersonaProfile.default_hitmonlee()
        self.backend: LLMBackend = backend or RuleBasedBilingualBackend()
        self.language_mode = language_mode
        self.max_history = max(2, int(max_history))
        self.history: list[DialogueTurn] = []

    def _resolve_language(self, user_text: str, override: LanguageMode | None) -> LanguageMode:
        mode = override or self.language_mode
        if mode == LanguageMode.AUTO:
            return LanguageMode.ZH if _CJK_RE.search(user_text) else LanguageMode.EN
        return mode

    def respond(
        self,
        user_text: str,
        *,
        context: dict[str, Any] | None = None,
        language_override: LanguageMode | None = None,
        timestamp_s: float = 0.0,
    ) -> DialogueReply:
        lang = self._resolve_language(user_text, language_override)
        reply = self.backend.generate(
            persona=self.persona,
            history=self.history,
            user_text=user_text,
            language=lang,
            context=context,
        )
        self.history.append(DialogueTurn(role="user", text=user_text, timestamp_s=timestamp_s))
        self.history.append(DialogueTurn(role="assistant", text=reply.text, timestamp_s=timestamp_s))
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history :]
        return reply

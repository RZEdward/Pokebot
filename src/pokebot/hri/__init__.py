"""Human-Robot Interaction — Voice Wake, Echo-Gated Audio, Dialogue, Eyes, Lighting & QR."""

from .audio_pipeline import (
    ASRAdapter,
    AudioActionOutput,
    AudioInputEvent,
    AudioInteractionFSM,
    AudioState,
    MockTTSAdapter,
    TTSAdapter,
    normalize_bilingual_singlish,
)
from .dialogue import (
    BilingualLine,
    DialogueEngine,
    DialogueReply,
    DialogueTurn,
    LLMBackend,
    LanguageMode,
    OpenAICompatibleLLMBackend,
    PersonaProfile,
    RuleBasedBilingualBackend,
    load_persona_profile,
)
from .lighting_controller import (
    COOL_WHITE_RGB,
    FAULT_RED_RGB,
    ICE_WHITE_RGB,
    LIGHTING_COLOR_PRESETS,
    OFF_RGB,
    WARM_AMBER_RGB,
    LightingCommand,
    LightingConfig,
    LightingController,
    LightingState,
)
from .pixel_display import (
    EyePixelMode,
    PixelDisplayController,
    PixelDisplayState,
    RearPixelMode,
    render_eye_oled_bitmap,
    render_rear_matrix_bitmap,
)
from .qr_provisioning import ProvisioningSession, QRProvisioningManager, render_qr_oled_128x128
from .voice_wake import (
    DEFAULT_HITMONLEE_CRY_WAV,
    OpenWakeWordBackend,
    SafetyContext,
    SkillCommand,
    SpeechToTextBackend,
    VoiceAction,
    WakeWordDetector,
    WakeWordRouter,
    WhisperTinyBackend,
    generate_hitmonlee_cry_wav,
)

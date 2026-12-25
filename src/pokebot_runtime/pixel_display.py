"""Expressive Micro-OLED Pixel Eyes & Stealth Dead-Front 128x64 Rear Pixel Matrix Controller.

Reusable across all 151 Pokebots:
  - Eye Micro-OLEDs stay 100% canon Hitmonlee white U-eyes in normal mode, and
    switch seamlessly on cue to pixel expressions (UwU hearts, Hayyaa fierce,
    sleep Zzz, audio equalizer, amber alert, torch beam).
  - Rear 128x64 dead-front smoked panel is completely invisible when OFF
    (STEALTH_OFF), and lights up on demand with battery/temp/IP telemetry,
    Mandarin practice flashcards, live voice equalizer, or Tokyo/SG street signs.
  - E-stop / thermal fault ALWAYS overrides both screens to crimson warning.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

import numpy as np


class EyePixelMode(str, Enum):
    CANON_U_EYES = "CANON_U_EYES"
    UWU_HEARTS = "UWU_HEARTS"
    UWU_CHEVRONS = "UWU_CHEVRONS"
    HAYYAA_FIERCE = "HAYYAA_FIERCE"
    SLEEP_ZZZ = "SLEEP_ZZZ"
    THINKING_EQ = "THINKING_EQ"
    WARN_ALERT = "WARN_ALERT"
    TORCH_BEAM = "TORCH_BEAM"
    ESTOP_CRIMSON = "ESTOP_CRIMSON"


class RearPixelMode(str, Enum):
    STEALTH_OFF = "STEALTH_OFF"
    STATUS_HUD = "STATUS_HUD"
    MANDARIN_CARD = "MANDARIN_CARD"
    VOICE_EQUALIZER = "VOICE_EQUALIZER"
    STREET_PASS_LEFT = "STREET_PASS_LEFT"
    HAPPY_EMOTE = "HAPPY_EMOTE"
    ESTOP_CRIMSON = "ESTOP_CRIMSON"


@dataclass(frozen=True)
class PixelDisplayState:
    eye_mode: EyePixelMode
    rear_mode: RearPixelMode
    eye_rgb: tuple[int, int, int]
    rear_rgb: tuple[int, int, int]
    brightness_scale: float
    rear_label: str
    estop_override: bool = False


def _draw_rect(buf: np.ndarray, x0: int, y0: int, x1: int, y1: int, col: tuple[int, int, int]) -> None:
    h, w, _ = buf.shape
    xa, xb = max(0, x0), min(w, x1)
    ya, yb = max(0, y0), min(h, y1)
    if xb > xa and yb > ya:
        buf[ya:yb, xa:xb] = col


def render_eye_oled_bitmap(
    mode: EyePixelMode,
    *,
    color: tuple[int, int, int] = (238, 246, 255),
    width: int = 64,
    height: int = 32,
    phase: float = 0.0,
) -> np.ndarray:
    """Render a crisp pixel-art frame (`H x W x 3` uint8) for one Hitmonlee Micro-OLED eye."""
    buf = np.zeros((height, width, 3), dtype=np.uint8)

    if mode == EyePixelMode.ESTOP_CRIMSON:
        c = (255, 42, 42)
        for i in range(6, 26):
            _draw_rect(buf, 16 + i, i, 20 + i, i + 3, c)
            _draw_rect(buf, 46 - i, i, 50 - i, i + 3, c)
        return buf

    if mode == EyePixelMode.CANON_U_EYES:
        # Sharp almond-U white eye silhouette matching locked V2 concept
        for y in range(6, 26):
            for x in range(14, 50):
                nx = (x - 32.0) / 15.0
                ny = (y - 16.0) / 9.5
                if nx * nx + ny * ny <= 1.0:
                    # Carve the iconic upper brow slit + inner pupil notch
                    if y < 13 and abs(x - 32) < 5:
                        continue
                    buf[y, x] = color
        return buf

    if mode == EyePixelMode.UWU_HEARTS:
        c = (255, 118, 186)
        heart = [
            "  ####    ####  ",
            " ######  ###### ",
            "################",
            "################",
            " ############## ",
            "  ############  ",
            "   ##########   ",
            "    ########    ",
            "     ######     ",
            "      ####      ",
            "       ##       ",
        ]
        ox, oy = 16, 5
        for ry, row in enumerate(heart):
            for rx, ch in enumerate(row):
                if ch == "#":
                    _draw_rect(buf, ox + rx * 2, oy + ry * 2, ox + rx * 2 + 2, oy + ry * 2 + 2, c)
        return buf

    if mode == EyePixelMode.UWU_CHEVRONS:
        c = (255, 145, 205)
        for k in range(10):
            _draw_rect(buf, 18 + k * 2, 7 + k, 22 + k * 2, 10 + k, c)
            _draw_rect(buf, 18 + k * 2, 23 - k, 22 + k * 2, 26 - k, c)
        return buf

    if mode == EyePixelMode.HAYYAA_FIERCE:
        c = (255, 92, 48)
        for x in range(10, 54):
            u = (x - 10) / 44.0
            yc = int(12 + 8 * u)
            _draw_rect(buf, x, yc - 3, x + 1, yc + 4, c)
        return buf

    if mode == EyePixelMode.SLEEP_ZZZ:
        c = (155, 195, 255)
        _draw_rect(buf, 16, 18, 48, 21, (100, 145, 210))
        # Cute pixel 'Z'
        _draw_rect(buf, 36, 5, 48, 7, c)
        for k in range(6):
            _draw_rect(buf, 46 - k * 2, 7 + k, 48 - k * 2, 9 + k, c)
        _draw_rect(buf, 36, 13, 48, 15, c)
        return buf

    if mode == EyePixelMode.THINKING_EQ:
        c = (120, 220, 255)
        heights = [8, 16, 22, 14, 20, 10]
        for idx, h_bar in enumerate(heights):
            hb = max(4, int(h_bar * (0.7 + 0.3 * np.sin(phase * 6.0 + idx))))
            x0 = 12 + idx * 7
            _draw_rect(buf, x0, 16 - hb // 2, x0 + 4, 16 + hb // 2, c)
        return buf

    if mode == EyePixelMode.WARN_ALERT:
        c = (255, 178, 48)
        _draw_rect(buf, 29, 5, 35, 19, c)
        _draw_rect(buf, 29, 22, 35, 27, c)
        return buf

    # TORCH_BEAM
    _draw_rect(buf, 8, 4, 56, 28, (255, 255, 255))
    return buf


def render_rear_matrix_bitmap(
    mode: RearPixelMode,
    *,
    battery_pct: float = 85.0,
    temp_c: float = 38.0,
    label: str = "READY",
    color: tuple[int, int, int] = (232, 168, 107),
    width: int = 128,
    height: int = 64,
    phase: float = 0.0,
) -> np.ndarray:
    """Render a crisp `128x64` pixel matrix frame for the stealth dead-front rear service flap."""
    buf = np.zeros((height, width, 3), dtype=np.uint8)
    if mode == RearPixelMode.STEALTH_OFF:
        return buf

    if mode == RearPixelMode.ESTOP_CRIMSON:
        c = (255, 42, 42)
        _draw_rect(buf, 2, 2, width - 2, 6, c)
        _draw_rect(buf, 2, height - 6, width - 2, height - 2, c)
        _draw_rect(buf, 58, 14, 70, 38, c)
        _draw_rect(buf, 58, 44, 70, 52, c)
        return buf

    if mode == RearPixelMode.STATUS_HUD:
        # Border + pixel battery gauge + thermal bar
        _draw_rect(buf, 4, 4, width - 4, 6, (50, 75, 105))
        _draw_rect(buf, 4, height - 6, width - 4, height - 4, (50, 75, 105))
        # Battery icon & fill
        _draw_rect(buf, 10, 14, 64, 34, (140, 165, 195))
        _draw_rect(buf, 12, 16, 62, 32, (0, 0, 0))
        _draw_rect(buf, 64, 19, 68, 29, (140, 165, 195))
        fill_w = int(46 * max(0.0, min(1.0, battery_pct / 100.0)))
        b_col = (56, 224, 134) if battery_pct >= 30.0 else (255, 155, 50)
        _draw_rect(buf, 14, 18, 14 + fill_w, 30, b_col)
        # Thermal mini-bar
        t_frac = max(0.0, min(1.0, (temp_c - 20.0) / 70.0))
        t_col = (95, 200, 255) if temp_c < 65.0 else (255, 110, 55)
        _draw_rect(buf, 10, 42, 10 + int(106 * t_frac), 50, t_col)
        # Active Wi-Fi/5G signal bars (top right)
        for i in range(4):
            bh = 5 + i * 4
            _draw_rect(buf, 86 + i * 8, 34 - bh, 91 + i * 8, 34, color)
        return buf

    if mode == RearPixelMode.VOICE_EQUALIZER:
        for i in range(14):
            amp = int(8 + 22 * abs(np.sin(phase * 5.0 + i * 0.55)))
            x0 = 8 + i * 8
            _draw_rect(buf, x0, 32 - amp, x0 + 5, 32 + amp, color)
        return buf

    if mode == RearPixelMode.STREET_PASS_LEFT:
        c = (96, 228, 164)
        # Bold pixel left-pointing chevron arrow for Tokyo/SG sidewalks!
        for k in range(18):
            _draw_rect(buf, 22 + k, 32 - k, 28 + k, 32 - k + 4, c)
            _draw_rect(buf, 22 + k, 32 + k - 4, 28 + k, 32 + k, c)
        _draw_rect(buf, 34, 28, 106, 36, c)
        return buf

    if mode == RearPixelMode.HAPPY_EMOTE:
        c = (255, 132, 198)
        # Cute pixel (^ _ ^) face + cheeks
        for k in range(8):
            _draw_rect(buf, 24 + k * 2, 24 - k, 27 + k * 2, 27 - k, c)
            _draw_rect(buf, 40 + k * 2, 17 + k, 43 + k * 2, 20 + k, c)
            _draw_rect(buf, 72 + k * 2, 24 - k, 75 + k * 2, 27 - k, c)
            _draw_rect(buf, 88 + k * 2, 17 + k, 91 + k * 2, 20 + k, c)
        _draw_rect(buf, 54, 42, 74, 46, (255, 220, 140))
        return buf

    # MANDARIN_CARD: stylized pixel border + accent underline (text rendered cleanly in PIL/OLED font layer)
    _draw_rect(buf, 6, 6, width - 6, 9, color)
    _draw_rect(buf, 6, height - 9, width - 6, height - 6, color)
    _draw_rect(buf, 14, 46, width - 14, 50, (120, 210, 255))
    return buf


class PixelDisplayController:
    """Coordinates Hitmonlee's expressive Micro-OLED eyes & stealth dead-front rear matrix."""

    def __init__(self) -> None:
        self.eye_mode: EyePixelMode = EyePixelMode.CANON_U_EYES
        self.rear_mode: RearPixelMode = RearPixelMode.STEALTH_OFF
        self.eye_rgb: tuple[int, int, int] = (238, 246, 255)
        self.rear_rgb: tuple[int, int, int] = (232, 168, 107)
        self.brightness_scale: float = 1.0
        self.rear_label: str = "STEALTH"
        self._estop_active: bool = False

    def set_estop(self, active: bool) -> None:
        self._estop_active = bool(active)

    def set_ambient_lux(self, lux: float) -> float:
        """Auto-dim pixel OLEDs indoors so they are never blinding, boost in bright sun."""
        if lux < 8.0:
            self.brightness_scale = 0.35
        elif lux < 120.0:
            self.brightness_scale = 0.65
        else:
            self.brightness_scale = 1.0
        return self.brightness_scale

    def sync_for_action(self, action_id: str | None, *, mandarin_hint: str = "") -> PixelDisplayState:
        """Automatically match eye expression & rear pixel display to the active Programmed Action."""
        if not action_id:
            self.eye_mode = EyePixelMode.CANON_U_EYES
            self.rear_mode = RearPixelMode.STATUS_HUD
            self.rear_label = "READY"
            return self.current_state()

        aid = action_id.lower()
        if aid == "uwu":
            self.eye_mode = EyePixelMode.UWU_HEARTS
            self.eye_rgb = (255, 118, 186)
            self.rear_mode = RearPixelMode.MANDARIN_CARD if mandarin_hint else RearPixelMode.HAPPY_EMOTE
            self.rear_label = mandarin_hint or "UwU 卖萌"
        elif aid in ("hayyaa", "guard"):
            self.eye_mode = EyePixelMode.HAYYAA_FIERCE
            self.eye_rgb = (255, 92, 48)
            self.rear_mode = RearPixelMode.MANDARIN_CARD
            self.rear_label = mandarin_hint or ("哈呀!" if aid == "hayyaa" else "防御")
        elif aid in ("wave", "dab"):
            self.eye_mode = EyePixelMode.CANON_U_EYES
            self.eye_rgb = (238, 246, 255)
            self.rear_mode = RearPixelMode.HAPPY_EMOTE
            self.rear_label = mandarin_hint or aid.upper()
        else:
            self.eye_mode = EyePixelMode.CANON_U_EYES
            self.eye_rgb = (238, 246, 255)
            self.rear_mode = RearPixelMode.STATUS_HUD
            self.rear_label = aid.upper()
        return self.current_state()

    def set_stealth_rear(self, enabled: bool = True) -> PixelDisplayState:
        self.rear_mode = RearPixelMode.STEALTH_OFF if enabled else RearPixelMode.STATUS_HUD
        self.rear_label = "STEALTH" if enabled else "STATUS"
        return self.current_state()

    def current_state(self) -> PixelDisplayState:
        if self._estop_active:
            return PixelDisplayState(
                eye_mode=EyePixelMode.ESTOP_CRIMSON,
                rear_mode=RearPixelMode.ESTOP_CRIMSON,
                eye_rgb=(255, 42, 42),
                rear_rgb=(255, 42, 42),
                brightness_scale=1.0,
                rear_label="E-STOP ACTIVE",
                estop_override=True,
            )
        return PixelDisplayState(
            eye_mode=self.eye_mode,
            rear_mode=self.rear_mode,
            eye_rgb=self.eye_rgb,
            rear_rgb=self.rear_rgb,
            brightness_scale=self.brightness_scale,
            rear_label=self.rear_label,
            estop_override=False,
        )

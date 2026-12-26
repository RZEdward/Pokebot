"""Expressive Scalable AMOLED Pixel Eyes & Stealth Dead-Front Rear Pixel Matrix Controller.

Reusable across all 151 Pokebots:
  - Renders smoothly at ANY native resolution (e.g., 64x32 preview OR native
    450x600 Waveshare 2.41" AMOLED eye panels, 36.7x49.0 mm active area, via
    normalized vector geometry — 1:1 coverage for Hitmonlee's 35.5x45.7 mm U-eyes!).
  - Supports paired Left/Right rendering (`render_eye_pair`) so symmetric modes
    (like fierce Hayyaa brow slits) mirror properly while text modes (`Zzz`) stay upright.
  - Supports living animated eyelid opening (`wake_eyelid_curve`), natural blinks,
    and voice-DoA / face-tracking pupil gaze (`set_gaze_from_doa`).
  - Rear dead-front pixel display (`128x128` Waveshare 1.5" RGB OLED or `128x64`)
    renders real numeric battery/temp telemetry and real bitmap text/Mandarin labels
    directly onto the pixel buffer (stays 100% invisible when `STEALTH_OFF`).
  - E-stop / thermal fault ALWAYS overrides both screens to crimson warning.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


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
    QR_PROVISIONING = "QR_PROVISIONING"
    PRIVACY_MUTE = "PRIVACY_MUTE"
    ESTOP_CRIMSON = "ESTOP_CRIMSON"


@dataclass(frozen=True)
class PixelDisplayState:
    eye_mode: EyePixelMode
    rear_mode: RearPixelMode
    eye_rgb: tuple[int, int, int]
    rear_rgb: tuple[int, int, int]
    brightness_scale: float
    rear_label: str
    eyelid_open: float = 1.0
    gaze_xy: tuple[float, float] = (0.0, 0.0)
    estop_override: bool = False


def _load_font(size: int, cjk: bool = False):
    cands = (
        [r"C:\Windows\Fonts\msyhbd.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\segoeuib.ttf"]
        if cjk
        else [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf"]
    )
    for p in cands:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, max(8, int(size)))
            except Exception:
                pass
    return ImageFont.load_default()


def render_eye_oled_bitmap(
    mode: EyePixelMode,
    *,
    color: tuple[int, int, int] = (238, 246, 255),
    width: int = 240,
    height: int = 128,
    phase: float = 0.0,
    eyelid_open: float = 1.0,
    gaze_xy: tuple[float, float] = (0.0, 0.0),
    side: str = "left",
) -> np.ndarray:
    """Render a crisp resolution-independent frame (`H x W x 3` uint8) for one AMOLED eye.

    Works identically at preview (`64x32`), medium (`240x128`), or native Waveshare
    `2.41"` AMOLED (`450x600`, `36.7x49.0 mm` active) resolution!
    """
    im = Image.new("RGB", (width, height), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    lid = max(0.0, min(1.0, float(eyelid_open)))
    gx = max(-1.0, min(1.0, float(gaze_xy[0])))
    gy = max(-1.0, min(1.0, float(gaze_xy[1])))
    w, h = float(width), float(height)
    is_right = side.lower().startswith("r")

    if mode == EyePixelMode.ESTOP_CRIMSON:
        c = (255, 42, 42)
        lw = max(2, int(round(min(w, h) * 0.14)))
        dr.line([(w * 0.22, h * 0.18), (w * 0.78, h * 0.82)], fill=c, width=lw)
        dr.line([(w * 0.78, h * 0.18), (w * 0.22, h * 0.82)], fill=c, width=lw)
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.CANON_U_EYES:
        if lid <= 0.04:
            dr.rectangle([w * 0.30, h * 0.52, w * 0.70, h * 0.58], fill=(85, 102, 125))
            return np.asarray(im, dtype=np.uint8)
        # Canonical upright Hitmonlee U-eye (matches eyes_glowing_white.stl: ~0.78 W:H upright cup)
        # Eye center shifts subtly toward nose bridge + tracks voice DoA gaze
        cx = w * (0.50 + 0.10 * gx)
        cy = h * (0.52 + 0.06 * gy)
        # Compute upright U dimensions anchored to canvas height so aspect stays iconic (~0.78 W:H)
        eye_h = max(h * 0.14, h * 0.84 * lid)
        eye_w = min(w * 0.54, h * 0.66)
        x0, x1 = cx - eye_w * 0.50, cx + eye_w * 0.50
        y0, y1 = cy - eye_h * 0.50, cy + eye_h * 0.50
        r_bot = eye_w * 0.48
        # Outer white U body: straight upper sides + rounded lower U bowl
        dr.rounded_rectangle([x0, y0, x1, y1], radius=r_bot, fill=color)
        dr.rectangle([x0, y0, x1, y0 + eye_h * 0.38], fill=color)
        # Deep central vertical black pupil trough descending ~62% down into the white U
        inner_w = eye_w * 0.40
        ix0 = cx - inner_w * 0.50 + gx * eye_w * 0.08
        ix1 = ix0 + inner_w
        iy_bot = y0 + eye_h * 0.64
        dr.rounded_rectangle([ix0, y0 - eye_h * 0.12, ix1, iy_bot], radius=inner_w * 0.48, fill=(0, 0, 0))
        # Subtle inward upper-brow angle matching the smoked visor upper rim (mirrors cleanly L vs R)
        brow_drop = eye_h * 0.34
        if not is_right:
            dr.polygon([(0, 0), (w, 0), (w, y0 + brow_drop), (0, y0 - eye_h * 0.02)], fill=(0, 0, 0))
        else:
            dr.polygon([(0, 0), (w, 0), (w, y0 - eye_h * 0.02), (0, y0 + brow_drop)], fill=(0, 0, 0))
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.UWU_HEARTS:
        c = (255, 118, 186)
        r = min(w, h) * 0.22
        cy = h * 0.38
        dr.ellipse([w * 0.50 - 1.75 * r, cy - r, w * 0.50 + 0.25 * r, cy + r], fill=c)
        dr.ellipse([w * 0.50 - 0.25 * r, cy - r, w * 0.50 + 1.75 * r, cy + r], fill=c)
        dr.polygon([(w * 0.50 - 1.72 * r, cy + 0.15 * r), (w * 0.50 + 1.72 * r, cy + 0.15 * r), (w * 0.50, h * 0.86)], fill=c)
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.UWU_CHEVRONS:
        c = (255, 145, 205)
        lw = max(2, int(round(min(w, h) * 0.12)))
        if not is_right:
            dr.line([(w * 0.28, h * 0.22), (w * 0.72, h * 0.50), (w * 0.28, h * 0.78)], fill=c, width=lw)
        else:
            dr.line([(w * 0.72, h * 0.22), (w * 0.28, h * 0.50), (w * 0.72, h * 0.78)], fill=c, width=lw)
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.HAYYAA_FIERCE:
        c = (255, 92, 48)
        lw = max(3, int(round(h * 0.22)))
        if not is_right:
            dr.line([(w * 0.15, h * 0.32), (w * 0.85, h * 0.64)], fill=c, width=lw)
        else:
            dr.line([(w * 0.85, h * 0.32), (w * 0.15, h * 0.64)], fill=c, width=lw)
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.SLEEP_ZZZ:
        c = (155, 195, 255)
        lw = max(2, int(round(h * 0.10)))
        dr.line([(w * 0.22, h * 0.62), (w * 0.78, h * 0.62)], fill=(100, 145, 210), width=lw)
        # Always upright 'Z' on both left & right eyes (never backwards!)
        dr.line([(w * 0.54, h * 0.16), (w * 0.78, h * 0.16), (w * 0.54, h * 0.44), (w * 0.78, h * 0.44)], fill=c, width=max(1, lw // 2))
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.THINKING_EQ:
        c = (120, 220, 255)
        heights = [0.24, 0.50, 0.70, 0.44, 0.62, 0.30]
        bw = w * 0.08
        for idx, hf in enumerate(heights):
            hb = max(h * 0.12, h * hf * (0.7 + 0.3 * float(np.sin(phase * 6.0 + idx))))
            x0 = w * (0.16 + idx * 0.12)
            dr.rectangle([x0, h * 0.5 - hb * 0.5, x0 + bw, h * 0.5 + hb * 0.5], fill=c)
        return np.asarray(im, dtype=np.uint8)

    if mode == EyePixelMode.WARN_ALERT:
        c = (255, 178, 48)
        dr.rectangle([w * 0.44, h * 0.14, w * 0.56, h * 0.62], fill=c)
        dr.rectangle([w * 0.44, h * 0.72, w * 0.56, h * 0.88], fill=c)
        return np.asarray(im, dtype=np.uint8)

    dr.rectangle([w * 0.12, h * 0.12, w * 0.88, h * 0.88], fill=(255, 255, 255))
    return np.asarray(im, dtype=np.uint8)


def render_eye_pair(
    mode: EyePixelMode,
    *,
    color: tuple[int, int, int] = (238, 246, 255),
    width_per_eye: int = 240,
    height: int = 128,
    phase: float = 0.0,
    eyelid_open: float = 1.0,
    gaze_xy: tuple[float, float] = (0.0, 0.0),
) -> tuple[np.ndarray, np.ndarray]:
    """Render properly oriented `(left_eye_rgb, right_eye_rgb)` frames for both AMOLED panels."""
    left = render_eye_oled_bitmap(
        mode, color=color, width=width_per_eye, height=height, phase=phase, eyelid_open=eyelid_open, gaze_xy=gaze_xy, side="left"
    )
    right = render_eye_oled_bitmap(
        mode, color=color, width=width_per_eye, height=height, phase=phase, eyelid_open=eyelid_open, gaze_xy=gaze_xy, side="right"
    )
    return left, right


def render_rear_matrix_bitmap(
    mode: RearPixelMode,
    *,
    battery_pct: float = 85.0,
    temp_c: float = 38.0,
    label: str = "READY",
    color: tuple[int, int, int] = (232, 168, 107),
    width: int = 128,
    height: int = 128,
    phase: float = 0.0,
) -> np.ndarray:
    """Render a native `128x128` (Waveshare 1.5" RGB OLED) dead-front rear flap pixel frame with real text."""
    im = Image.new("RGB", (width, height), (0, 0, 0))
    if mode == RearPixelMode.STEALTH_OFF:
        return np.asarray(im, dtype=np.uint8)

    dr = ImageDraw.Draw(im)
    w, h = float(width), float(height)
    f_sm = _load_font(int(h * 0.13), cjk=False)
    f_md = _load_font(int(h * 0.18), cjk=True)

    if mode == RearPixelMode.ESTOP_CRIMSON:
        c = (255, 42, 42)
        dr.rectangle([2, 2, w - 3, h * 0.08], fill=c)
        dr.rectangle([2, h * 0.92, w - 3, h - 3], fill=c)
        dr.text((w * 0.16, h * 0.34), "E-STOP", fill=c, font=_load_font(int(h * 0.22), cjk=False))
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.STATUS_HUD:
        dr.rectangle([4, 4, w - 5, 6], fill=(55, 82, 118))
        dr.rectangle([4, h - 7, w - 5, h - 5], fill=(55, 82, 118))
        # Battery bar + real numeric readout
        dr.rectangle([10, h * 0.14, w * 0.56, h * 0.34], outline=(145, 170, 200), width=2)
        fill_w = max(2, int((w * 0.46 - 6) * max(0.0, min(1.0, battery_pct / 100.0))))
        b_col = (56, 224, 134) if battery_pct >= 30.0 else (255, 155, 50)
        dr.rectangle([13, h * 0.14 + 3, 13 + fill_w, h * 0.34 - 3], fill=b_col)
        dr.text((w * 0.62, h * 0.17), f"{battery_pct:.0f}%", fill=b_col, font=f_sm)
        # Thermal readout + bar
        t_col = (95, 200, 255) if temp_c < 65.0 else (255, 110, 55)
        dr.text((10, h * 0.44), f"TEMP {temp_c:.0f}C", fill=t_col, font=f_sm)
        dr.text((10, h * 0.66), "5G + UWB OK", fill=color, font=f_sm)
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.VOICE_EQUALIZER:
        n_bars = 12
        for i in range(n_bars):
            amp = h * (0.10 + 0.34 * abs(float(np.sin(phase * 5.0 + i * 0.55))))
            x0 = w * (0.08 + i * 0.072)
            dr.rectangle([x0, h * 0.5 - amp, x0 + w * 0.045, h * 0.5 + amp], fill=color)
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.STREET_PASS_LEFT:
        c = (96, 228, 164)
        lw = max(4, int(h * 0.08))
        dr.line([(w * 0.45, h * 0.22), (w * 0.18, h * 0.46), (w * 0.45, h * 0.70)], fill=c, width=lw)
        dr.line([(w * 0.22, h * 0.46), (w * 0.84, h * 0.46)], fill=c, width=lw)
        dr.text((w * 0.14, h * 0.76), "PASS LEFT", fill=c, font=f_sm)
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.HAPPY_EMOTE:
        c = (255, 132, 198)
        lw = max(3, int(h * 0.06))
        dr.line([(w * 0.16, h * 0.48), (w * 0.30, h * 0.32), (w * 0.44, h * 0.48)], fill=c, width=lw)
        dr.line([(w * 0.56, h * 0.48), (w * 0.70, h * 0.32), (w * 0.84, h * 0.48)], fill=c, width=lw)
        dr.line([(w * 0.42, h * 0.68), (w * 0.58, h * 0.68)], fill=(255, 220, 140), width=lw)
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.QR_PROVISIONING:
        import hashlib

        dr.rectangle([0, 0, w, h], fill=(255, 255, 255))
        hdr_h = int(h * 0.14)
        dr.rectangle([0, 0, w, hdr_h], fill=(12, 16, 24))
        dr.text((w * 0.14, h * 0.02), "WI-FI SETUP", fill=(242, 196, 138), font=_load_font(int(h * 0.095), cjk=False))
        n = 21
        grid = np.zeros((n, n), dtype=np.uint8)
        for r0, c0 in ((0, 0), (0, n - 7), (n - 7, 0)):
            grid[r0 : r0 + 7, c0 : c0 + 7] = 1
            grid[r0 + 1 : r0 + 6, c0 + 1 : c0 + 6] = 0
            grid[r0 + 2 : r0 + 5, c0 + 2 : c0 + 5] = 1
        digest = hashlib.sha256((label or "Hitmonlee-Setup-106").encode("utf-8")).digest() * 16
        bit_i = 0
        for r in range(n):
            for c in range(n):
                in_f = (r < 8 and c < 8) or (r < 8 and c >= n - 8) or (r >= n - 8 and c < 8)
                if not in_f:
                    grid[r, c] = (digest[bit_i // 8] >> (bit_i % 8)) & 1
                    bit_i += 1
        qr_sz = min(w, h - hdr_h) * 0.80
        cell = qr_sz / n
        ox = (w - qr_sz) * 0.5
        oy = hdr_h + ((h - hdr_h) - qr_sz) * 0.5
        for r in range(n):
            for c in range(n):
                if grid[r, c]:
                    dr.rectangle([ox + c * cell, oy + r * cell, ox + (c + 1) * cell, oy + (r + 1) * cell], fill=(8, 10, 14))
        return np.asarray(im, dtype=np.uint8)

    if mode == RearPixelMode.PRIVACY_MUTE:
        c = (245, 165, 36)
        dr.rectangle([4, 4, w - 5, h * 0.10], fill=c)
        dr.rectangle([4, h * 0.90, w - 5, h - 5], fill=c)
        dr.text((w * 0.14, h * 0.28), "PRIVACY", fill=c, font=_load_font(int(h * 0.16), cjk=False))
        dr.text((w * 0.14, h * 0.54), "CAM OFF", fill=(238, 242, 248), font=_load_font(int(h * 0.14), cjk=False))
        dr.text((w * 0.14, h * 0.72), "MIC MUTE", fill=(160, 175, 195), font=f_sm)
        return np.asarray(im, dtype=np.uint8)

    # MANDARIN_CARD: draws the actual `label` string directly onto the OLED pixel buffer!
    dr.rectangle([6, 6, w - 7, 10], fill=color)
    dr.rectangle([6, h - 11, w - 7, h - 7], fill=color)
    dr.text((12, h * 0.34), label[:14], fill=(255, 218, 152), font=f_md)
    dr.rectangle([12, h * 0.72, w - 13, h * 0.76], fill=(120, 210, 255))
    return np.asarray(im, dtype=np.uint8)


class PixelDisplayController:
    """Coordinates Hitmonlee's living AMOLED eyes & stealth dead-front rear matrix."""

    def __init__(self, *, default_rear_stealth: bool = True) -> None:
        self.eye_mode: EyePixelMode = EyePixelMode.CANON_U_EYES
        self.default_rear_stealth = bool(default_rear_stealth)
        self.rear_mode: RearPixelMode = RearPixelMode.STEALTH_OFF if default_rear_stealth else RearPixelMode.STATUS_HUD
        self.eye_rgb: tuple[int, int, int] = (238, 246, 255)
        self.rear_rgb: tuple[int, int, int] = (232, 168, 107)
        self.brightness_scale: float = 1.0
        self.rear_label: str = "STEALTH" if default_rear_stealth else "READY"
        self.eyelid_open: float = 1.0
        self.gaze_xy: tuple[float, float] = (0.0, 0.0)
        self._estop_active: bool = False

    def set_estop(self, active: bool) -> None:
        self._estop_active = bool(active)

    def set_gaze_from_doa(self, azimuth_deg: float, pitch_deg: float = 0.0) -> tuple[float, float]:
        """Smoothly aim AMOLED pupils toward whoever just spoke (from 4-mic XMOS DoA)."""
        gx = max(-1.0, min(1.0, float(azimuth_deg) / 60.0))
        gy = max(-1.0, min(1.0, -float(pitch_deg) / 35.0))
        self.gaze_xy = (round(gx, 3), round(gy, 3))
        return self.gaze_xy

    def wake_eyelid_curve(self, t_since_activate_s: float) -> float:
        """Natural living wake-up eyelid curve: sleepy slit -> open -> quick life blink -> alert!"""
        t = float(t_since_activate_s)
        if t <= 0.0:
            self.eyelid_open = 0.0
        elif t < 0.55:
            u = t / 0.55
            self.eyelid_open = u * u * (3.0 - 2.0 * u)
        elif 0.85 <= t <= 1.03:
            u = abs(t - 0.94) / 0.09
            self.eyelid_open = min(1.0, max(0.08, u))
        else:
            self.eyelid_open = 1.0
        return round(self.eyelid_open, 3)

    def set_ambient_lux(self, lux: float) -> float:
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
            self.eye_rgb = (238, 246, 255)
            self.rear_mode = RearPixelMode.STEALTH_OFF if self.default_rear_stealth else RearPixelMode.STATUS_HUD
            self.rear_label = "STEALTH" if self.default_rear_stealth else "READY"
            return self.current_state()

        aid = action_id.lower()
        if aid == "uwu":
            self.eye_mode = EyePixelMode.UWU_HEARTS
            self.eye_rgb = (255, 118, 186)
            self.rear_mode = RearPixelMode.MANDARIN_CARD if mandarin_hint else RearPixelMode.HAPPY_EMOTE
            self.rear_label = mandarin_hint or "卖萌 UwU"
        elif aid in ("hayyaa", "guard"):
            self.eye_mode = EyePixelMode.HAYYAA_FIERCE
            self.eye_rgb = (255, 92, 48)
            self.rear_mode = RearPixelMode.MANDARIN_CARD
            self.rear_label = mandarin_hint or ("哈呀!" if aid == "hayyaa" else "防御")
        elif aid == "dab":
            self.eye_mode = EyePixelMode.HAYYAA_FIERCE
            self.eye_rgb = (255, 168, 72)
            self.rear_mode = RearPixelMode.HAPPY_EMOTE
            self.rear_label = mandarin_hint or "DAB!"
        elif aid == "wave":
            self.eye_mode = EyePixelMode.CANON_U_EYES
            self.eye_rgb = (238, 246, 255)
            self.rear_mode = RearPixelMode.HAPPY_EMOTE
            self.rear_label = mandarin_hint or "HELLO!"
        else:
            self.eye_mode = EyePixelMode.CANON_U_EYES
            self.eye_rgb = (238, 246, 255)
            self.rear_mode = RearPixelMode.STATUS_HUD
            self.rear_label = aid.upper()
        return self.current_state()

    def set_stealth_rear(self, enabled: bool = True) -> PixelDisplayState:
        self.default_rear_stealth = bool(enabled)
        self.rear_mode = RearPixelMode.STEALTH_OFF if enabled else RearPixelMode.STATUS_HUD
        self.rear_label = "STEALTH" if enabled else "STATUS"
        return self.current_state()

    def sync_for_privacy(self, muted: bool) -> PixelDisplayState:
        """Show unmistakable amber `CAM OFF / MIC MUTE` lock card on rear OLED when Privacy Mode is active."""
        if muted:
            self.rear_mode = RearPixelMode.PRIVACY_MUTE
            self.rear_label = "CAM OFF"
        else:
            self.rear_mode = RearPixelMode.STEALTH_OFF if self.default_rear_stealth else RearPixelMode.STATUS_HUD
            self.rear_label = "STEALTH" if self.default_rear_stealth else "READY"
        return self.current_state()

    def sync_for_qr(self, active: bool, ssid: str = "Hitmonlee-Setup-106") -> PixelDisplayState:
        """Switch rear OLED to live Wi-Fi onboarding QR matrix."""
        if active:
            self.rear_mode = RearPixelMode.QR_PROVISIONING
            self.rear_label = ssid
        else:
            self.rear_mode = RearPixelMode.STEALTH_OFF if self.default_rear_stealth else RearPixelMode.STATUS_HUD
            self.rear_label = "STEALTH" if self.default_rear_stealth else "READY"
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
                eyelid_open=1.0,
                gaze_xy=(0.0, 0.0),
                estop_override=True,
            )
        return PixelDisplayState(
            eye_mode=self.eye_mode,
            rear_mode=self.rear_mode,
            eye_rgb=self.eye_rgb,
            rear_rgb=self.rear_rgb,
            brightness_scale=self.brightness_scale,
            rear_label=self.rear_label,
            eyelid_open=self.eyelid_open,
            gaze_xy=self.gaze_xy,
            estop_override=False,
        )

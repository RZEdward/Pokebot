"""Production Binary Hardware Wire Codecs for Hitmonlee V2 (`wire_codecs.py`).

Implements exact bit-level frame codecs for all 4 physical buses on Hitmonlee V2:
  1. RobStride CAN-FD 29-bit MIT Mode (`RS-04`, `RS-03`, `RS-02`, `RS-00`) + 2x2 Ankle Differential Jacobian
  2. Dynamixel Protocol 2.0 (1 Mbps TTL, 12x XC330-T288-T) with real CRC-16/IBM & 0xFD byte-stuffing
  3. JBD 200A 13S BMS Binary UART (`0xDD 0xA5 0x03/04`, big-endian checksum, V/A/SoC/protection/4xNTC)
  4. STM32G4 50 ms Watchdog Heartbeat Frame (16-byte struct `<2sBHIBBH2s` + CRC-16/CCITT)
"""

from __future__ import annotations

import struct
from dataclasses import dataclass

import numpy as np

# ---------------------------------------------------------------------------
# 1. RobStride Per-Model 29-bit Extended MIT CAN-FD Codec + Ankle Jacobian
# ---------------------------------------------------------------------------
ROBSTRIDE_SCALES: dict[str, tuple[float, float, float, float, float]] = {
    # model: (p_max_rad, v_max_rad_s, kp_max, kd_max, tau_max_nm)
    "RS-04": (12.57, 15.0, 5000.0, 100.0, 120.0),
    "RS-03": (12.57, 20.0, 5000.0, 100.0, 60.0),
    "RS-02": (12.57, 44.0, 500.0, 5.0, 17.0),
    "RS-00": (12.57, 33.0, 500.0, 5.0, 14.0),
}


def _f2u(val: float, lo: float, hi: float, bits: int) -> int:
    c = max(lo, min(hi, float(val)))
    return int(round((c - lo) * ((1 << bits) - 1) / (hi - lo)))


def _u2f(u: int, lo: float, hi: float, bits: int) -> float:
    return float(u) * (hi - lo) / float((1 << bits) - 1) + lo


def pack_robstride_mit(
    model: str,
    node_id: int,
    *,
    p_rad: float,
    v_rad_s: float,
    kp: float,
    kd: float,
    tau_nm: float,
) -> tuple[int, bytes]:
    """Pack a RobStride 29-bit extended arbitration ID + 8-byte MIT Mode-1 command payload."""
    p_max, v_max, kp_max, kd_max, t_max = ROBSTRIDE_SCALES[model]
    t_u16 = _f2u(tau_nm, -t_max, t_max, 16)
    arb_id = (1 << 24) | (t_u16 << 8) | (int(node_id) & 0xFF)
    p_u16 = _f2u(p_rad, -p_max, p_max, 16)
    v_u16 = _f2u(v_rad_s, -v_max, v_max, 16)
    kp_u16 = _f2u(kp, 0.0, kp_max, 16)
    kd_u16 = _f2u(kd, 0.0, kd_max, 16)
    data = struct.pack(">HHHH", p_u16, v_u16, kp_u16, kd_u16)
    return arb_id, data


@dataclass(frozen=True)
class RobStrideFeedback:
    node_id: int
    mode: int
    fault_bits: int
    p_rad: float
    v_rad_s: float
    tau_nm: float
    temp_c: float


def unpack_robstride_feedback(model: str, arb_id: int, data: bytes) -> RobStrideFeedback:
    """Unpack a RobStride 29-bit comm_type=2 feedback frame."""
    if len(data) < 8:
        raise ValueError(f"Expected 8-byte RobStride frame, got {len(data)}")
    p_max, v_max, _, _, t_max = ROBSTRIDE_SCALES[model]
    node_id = (arb_id >> 8) & 0xFF
    fault_bits = (arb_id >> 16) & 0x3F
    mode = (arb_id >> 22) & 0x03
    p_u, v_u, t_u, temp_u = struct.unpack(">HHHH", data[:8])
    return RobStrideFeedback(
        node_id=node_id,
        mode=mode,
        fault_bits=fault_bits,
        p_rad=round(_u2f(p_u, -p_max, p_max, 16), 5),
        v_rad_s=round(_u2f(v_u, -v_max, v_max, 16), 5),
        tau_nm=round(_u2f(t_u, -t_max, t_max, 16), 4),
        temp_c=round(float(temp_u) * 0.1, 1),
    )


def ankle_joint_to_pushrods(pitch: float, roll: float, side: str = "left") -> tuple[float, float]:
    """Map virtual ankle (pitch, roll) -> 2x RS-03 pushrod motor angles via 2x2 Jacobian."""
    j = np.array([[0.90, 0.90], [0.60, -0.60]]) if side == "left" else np.array([[0.90, 0.90], [-0.60, 0.60]])
    m_vec = np.linalg.solve(j, np.array([pitch, roll], dtype=np.float64))
    return float(m_vec[0]), float(m_vec[1])


def pushrods_to_ankle_joint(m_inner: float, m_outer: float, side: str = "left") -> tuple[float, float]:
    """Map 2x RS-03 pushrod motor angles -> virtual ankle (pitch, roll)."""
    j = np.array([[0.90, 0.90], [0.60, -0.60]]) if side == "left" else np.array([[0.90, 0.90], [-0.60, 0.60]])
    v = j @ np.array([m_inner, m_outer], dtype=np.float64)
    return float(v[0]), float(v[1])


# ---------------------------------------------------------------------------
# 2. Dynamixel Protocol 2.0 Codec (Real CRC-16/IBM + 0xFD Byte-Stuffing)
# ---------------------------------------------------------------------------
def _make_dxl_crc16_table() -> tuple[int, ...]:
    table: list[int] = []
    for i in range(256):
        c = i << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x8005) & 0xFFFF if (c & 0x8000) else ((c << 1) & 0xFFFF)
        table.append(c)
    return tuple(table)


_DXL_CRC_TABLE = _make_dxl_crc16_table()


def dxl_crc16(data: bytes) -> int:
    crc = 0
    for b in data:
        idx = ((crc >> 8) ^ b) & 0xFF
        crc = ((crc << 8) ^ _DXL_CRC_TABLE[idx]) & 0xFFFF
    return crc


def _dxl_byte_stuff(payload: bytes) -> bytes:
    out = bytearray()
    for b in payload:
        out.append(b)
        if len(out) >= 3 and out[-3] == 0xFF and out[-2] == 0xFF and out[-1] == 0xFD:
            out.append(0xFD)
    return bytes(out)


def pack_dxl_sync_write_goal_pos(
    targets_ticks: dict[int, int],
    *,
    start_addr: int = 116,  # Goal Position (4 bytes) on XC330-T288-T
) -> bytes:
    """Build a valid Dynamixel Protocol 2.0 SyncWrite (0x83) packet with stuffing & CRC-16/IBM."""
    raw_params = bytearray(struct.pack("<HH", start_addr, 4))
    for servo_id, ticks in sorted(targets_ticks.items()):
        clamped = max(0, min(4095, int(ticks)))
        raw_params.extend(struct.pack("<Bi", int(servo_id) & 0xFF, clamped))
    stuffed = _dxl_byte_stuff(bytes(raw_params))
    length = 1 + len(stuffed) + 2  # INST + params + CRC(2)
    header_and_body = bytes([0xFF, 0xFF, 0xFD, 0x00, 0xFE]) + struct.pack("<HB", length, 0x83) + stuffed
    crc = dxl_crc16(header_and_body)
    return header_and_body + struct.pack("<H", crc)


def verify_dxl_packet_crc(packet: bytes) -> bool:
    if len(packet) < 10 or packet[:4] != b"\xff\xff\xfd\x00":
        return False
    expected = struct.unpack("<H", packet[-2:])[0]
    return dxl_crc16(packet[:-2]) == expected


# ---------------------------------------------------------------------------
# 3. JBD 200A 13S BMS Binary UART Codec (0xDD 0xA5 0x03)
# ---------------------------------------------------------------------------
def build_jbd_basic_info_query() -> bytes:
    return bytes([0xDD, 0xA5, 0x03, 0x00, 0xFF, 0xFD, 0x77])


@dataclass(frozen=True)
class JBDBasicInfo:
    pack_voltage_v: float
    pack_current_a: float
    soc_pct: float
    protection_flags: int
    ovp_fault: bool
    uvp_fault: bool
    otp_fault: bool
    ntc_temps_c: tuple[float, ...]


def encode_jbd_basic_info_response(
    *,
    pack_voltage_v: float,
    pack_current_a: float,
    soc_pct: int,
    protection_flags: int = 0,
    ntc_temps_c: tuple[float, ...] = (30.5, 31.2, 30.8, 31.0),
) -> bytes:
    """Build a spec-accurate JBD BMS 0x03 response frame (used for bench sim & parser verification)."""
    v_u16 = int(round(pack_voltage_v * 100.0))
    a_i16 = int(round(pack_current_a * 100.0))
    rem_cap = int(round(soc_pct * 20))
    nom_cap = 2000
    cycles = 12
    prod_date = 0x3025
    bal_lo, bal_hi = 0, 0
    sw_ver = 0x25
    mos_ctrl = 0x03
    cells = 13
    n_ntc = len(ntc_temps_c)
    body = bytearray(
        struct.pack(
            ">HhHHHHHHBBBBBB",
            v_u16, a_i16, rem_cap, nom_cap, cycles, prod_date, bal_lo, bal_hi,
            (protection_flags >> 8) & 0xFF, protection_flags & 0xFF,
            sw_ver, max(0, min(100, int(soc_pct))), mos_ctrl, cells,
        )
    )
    body.append(n_ntc)
    for tc in ntc_temps_c:
        body.extend(struct.pack(">H", int(round(tc * 10.0 + 2731.0))))
    length = len(body)
    chk = (0x10000 - (0x00 + length + sum(body))) & 0xFFFF
    return bytes([0xDD, 0x03, 0x00, length]) + bytes(body) + struct.pack(">H", chk) + bytes([0x77])


def parse_jbd_basic_info_response(frame: bytes) -> JBDBasicInfo:
    """Validate checksum & parse JBD 200A 13S BMS 0x03 UART response."""
    if len(frame) < 27 or frame[0] != 0xDD or frame[1] != 0x03 or frame[-1] != 0x77:
        raise ValueError("Invalid JBD BMS frame framing")
    status = frame[2]
    length = frame[3]
    if status != 0x00 or len(frame) != 4 + length + 3:
        raise ValueError(f"Invalid JBD BMS status={status} or length={length}")
    body = frame[4 : 4 + length]
    rx_chk = struct.unpack(">H", frame[4 + length : 6 + length])[0]
    calc_chk = (0x10000 - (status + length + sum(body))) & 0xFFFF
    if rx_chk != calc_chk:
        raise ValueError(f"JBD BMS checksum mismatch: rx=0x{rx_chk:04x} calc=0x{calc_chk:04x}")
    v_u16, a_i16 = struct.unpack(">Hh", body[0:4])
    prot = struct.unpack(">H", body[16:18])[0]
    soc = float(body[19])
    n_ntc = body[22]
    temps: list[float] = []
    for i in range(n_ntc):
        raw_t = struct.unpack(">H", body[23 + 2 * i : 25 + 2 * i])[0]
        temps.append(round((raw_t - 2731) * 0.1, 1))
    return JBDBasicInfo(
        pack_voltage_v=round(v_u16 * 0.01, 2),
        pack_current_a=round(a_i16 * 0.01, 2),
        soc_pct=soc,
        protection_flags=prot,
        ovp_fault=bool(prot & 0x0005),
        uvp_fault=bool(prot & 0x000A),
        otp_fault=bool(prot & 0x0050),
        ntc_temps_c=tuple(temps),
    )


# ---------------------------------------------------------------------------
# 4. STM32G4 50 ms Watchdog Heartbeat Frame (16 bytes + CRC-16/CCITT)
# ---------------------------------------------------------------------------
def crc16_ccitt(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else ((crc << 1) & 0xFFFF)
    return crc


@dataclass(frozen=True)
class STM32Heartbeat:
    seq: int
    flags: int
    monotonic_ms: int
    l0_health: int
    fan_pwm: int


def pack_stm32_heartbeat(hb: STM32Heartbeat) -> bytes:
    """Pack exact 16-byte STM32G4 50 ms watchdog frame (`<2sBHIBBBH2s`)."""
    head = struct.pack(
        "<2sBHIBBB",
        b"\xaa\x55",
        hb.seq & 0xFF,
        hb.flags & 0xFFFF,
        hb.monotonic_ms & 0xFFFFFFFF,
        hb.l0_health & 0xFF,
        hb.fan_pwm & 0xFF,
        0,  # reserved alignment byte -> exact 16-byte frame
    )
    crc = crc16_ccitt(head)
    return head + struct.pack("<H2s", crc, b"\r\n")


def unpack_stm32_heartbeat(frame: bytes) -> STM32Heartbeat:
    if len(frame) != 16 or frame[:2] != b"\xaa\x55" or frame[14:16] != b"\r\n":
        raise ValueError("Invalid STM32 watchdog frame framing")
    _, seq, flags, mono_ms, health, fan, _rsv, rx_crc, _ = struct.unpack("<2sBHIBBBH2s", frame)
    if crc16_ccitt(frame[:12]) != rx_crc:
        raise ValueError("STM32 watchdog CRC-16/CCITT mismatch")
    return STM32Heartbeat(seq=seq, flags=flags, monotonic_ms=mono_ms, l0_health=health, fan_pwm=fan)

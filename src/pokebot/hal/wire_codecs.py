"""Production Binary Hardware Wire Codecs for Hitmonlee V2 (`wire_codecs.py`).

Implements exact bit-level frame codecs for all 4 physical buses on Hitmonlee V2:
  1. RobStride CAN-FD 29-bit MIT Mode (`RS-04`, `RS-03`, `RS-02`, `RS-00`) + bring-up commands
     (enable=3, disable=4, zero=6, set-mode=18) + Virtual-Work-Consistent 2x2 Ankle Differential Jacobian
  2. Dynamixel Protocol 2.0 (1 Mbps TTL, 12x XC330-T288-T): SyncWrite (0x83), SyncRead (0x82),
     Status Packet (0x55) parser, rad<->ticks conversion, full INST+PARAMS 0xFD stuffing & CRC-16/IBM
  3. JBD 200A 13S BMS Binary UART (`0xDD 0xA5 0x03/04`, big-endian checksum, all 13 protection bits,
     MOSFET state, strict NTC bounds check)
  4. STM32G4 50 ms Watchdog TX Heartbeat + RX Status Frame (exact 16-byte `<2sBHIBBBH2s` + CRC-16/CCITT)
"""

from __future__ import annotations

import math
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


def pack_robstride_enable(node_id: int, host_id: int = 0xFD) -> tuple[int, bytes]:
    """RobStride comm_type=3: Enable motor torque."""
    return (3 << 24) | ((host_id & 0xFF) << 8) | (node_id & 0xFF), bytes(8)


def pack_robstride_disable(node_id: int, host_id: int = 0xFD, clear_fault: bool = False) -> tuple[int, bytes]:
    """RobStride comm_type=4: Disable motor torque (0 Nm freewheel)."""
    return (4 << 24) | ((host_id & 0xFF) << 8) | (node_id & 0xFF), bytes([1 if clear_fault else 0]) + bytes(7)


def pack_robstride_zero_encoder(node_id: int, host_id: int = 0xFD) -> tuple[int, bytes]:
    """RobStride comm_type=6: Set current mechanical angle as zero offset."""
    return (6 << 24) | ((host_id & 0xFF) << 8) | (node_id & 0xFF), bytes([1]) + bytes(7)


def pack_robstride_set_mode(node_id: int, run_mode: int = 0, host_id: int = 0xFD) -> tuple[int, bytes]:
    """RobStride comm_type=18: Write parameter 0x7005 (`run_mode`: 0=MIT Motion Control)."""
    return (18 << 24) | ((host_id & 0xFF) << 8) | (node_id & 0xFF), struct.pack("<HHBBBB", 0x7005, 0, run_mode & 0xFF, 0, 0, 0)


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
    """Unpack and strictly validate a RobStride 29-bit comm_type=2 feedback frame."""
    if len(data) < 8:
        raise ValueError(f"Expected 8-byte RobStride frame, got {len(data)}")
    comm_type = (arb_id >> 24) & 0x1F
    if comm_type != 2:
        raise ValueError(f"Unexpected RobStride comm_type={comm_type} (expected 2 for motor feedback)")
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


def _ankle_torque_jacobian(side: str) -> np.ndarray:
    """Return torque-summation Jacobian J where `tau_v = J @ tau_m` and by virtual work `q_m = J.T @ q_v`."""
    return np.array([[0.90, 0.90], [0.60, -0.60]], dtype=np.float64) if side == "left" else np.array([[0.90, 0.90], [-0.60, 0.60]], dtype=np.float64)


def ankle_joint_to_pushrods(pitch: float, roll: float, side: str = "left") -> tuple[float, float]:
    """Map virtual ankle (pitch, roll) -> 2x RS-03 pushrod motor angles obeying virtual work `q_m = J.T @ q_v`."""
    j = _ankle_torque_jacobian(side)
    m_vec = j.T @ np.array([pitch, roll], dtype=np.float64)
    return float(m_vec[0]), float(m_vec[1])


def pushrods_to_ankle_joint(m_inner: float, m_outer: float, side: str = "left") -> tuple[float, float]:
    """Map 2x RS-03 pushrod motor angles -> virtual ankle (pitch, roll) via `q_v = J^{-T} @ q_m`."""
    j = _ankle_torque_jacobian(side)
    v = np.linalg.solve(j.T, np.array([m_inner, m_outer], dtype=np.float64))
    return float(v[0]), float(v[1])


def ankle_torque_to_pushrod_torques(tau_pitch: float, tau_roll: float, side: str = "left") -> tuple[float, float]:
    """Map virtual ankle torque `(tau_pitch, tau_roll)` -> 2x RS-03 motor torques via `tau_m = J^{-1} @ tau_v`."""
    j = _ankle_torque_jacobian(side)
    tm = np.linalg.solve(j, np.array([tau_pitch, tau_roll], dtype=np.float64))
    return float(tm[0]), float(tm[1])


def pushrod_torques_to_ankle_torque(tau_inner: float, tau_outer: float, side: str = "left") -> tuple[float, float]:
    """Map 2x RS-03 motor torques -> virtual ankle torque via `tau_v = J @ tau_m` (108 Nm pitch / 72 Nm roll)."""
    j = _ankle_torque_jacobian(side)
    tv = j @ np.array([tau_inner, tau_outer], dtype=np.float64)
    return float(tv[0]), float(tv[1])


# ---------------------------------------------------------------------------
# 2. Dynamixel Protocol 2.0 Codec (Real CRC-16/IBM + Full 0xFD Byte-Stuffing)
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


def _dxl_byte_unstuff(payload: bytes) -> bytes:
    out = bytearray()
    i = 0
    n = len(payload)
    while i < n:
        out.append(payload[i])
        if len(out) >= 3 and out[-3] == 0xFF and out[-2] == 0xFF and out[-1] == 0xFD:
            if i + 1 < n and payload[i + 1] == 0xFD:
                i += 1
        i += 1
    return bytes(out)


def dxl_rad_to_ticks(rad: float, *, zero_offset_rad: float = 0.0, sign: int = 1) -> int:
    """Convert joint radians -> Dynamixel XC330 12-bit ticks (2048 = 0 rad, 4096 ticks / 2pi)."""
    ticks = int(round(2048.0 + (sign * (rad - zero_offset_rad)) * (2048.0 / math.pi)))
    return max(0, min(4095, ticks))


def dxl_ticks_to_rad(ticks: int, *, zero_offset_rad: float = 0.0, sign: int = 1) -> float:
    """Convert Dynamixel XC330 ticks -> joint radians."""
    return sign * ((float(ticks) - 2048.0) * (math.pi / 2048.0)) + zero_offset_rad


def pack_dxl_sync_write_goal_pos(
    targets_ticks: dict[int, int],
    *,
    start_addr: int = 116,  # Goal Position (4 bytes) on XC330-T288-T
) -> bytes:
    """Build a valid Dynamixel Protocol 2.0 SyncWrite (0x83) packet with full INST+PARAMS stuffing & CRC-16/IBM."""
    raw_body = bytearray([0x83])
    raw_body.extend(struct.pack("<HH", start_addr, 4))
    for servo_id, ticks in sorted(targets_ticks.items()):
        clamped = max(0, min(4095, int(ticks)))
        raw_body.extend(struct.pack("<Bi", int(servo_id) & 0xFF, clamped))
    stuffed_body = _dxl_byte_stuff(bytes(raw_body))
    length = len(stuffed_body) + 2  # INST+PARAMS + CRC(2)
    header_and_body = bytes([0xFF, 0xFF, 0xFD, 0x00, 0xFE]) + struct.pack("<H", length) + stuffed_body
    crc = dxl_crc16(header_and_body)
    return header_and_body + struct.pack("<H", crc)


def pack_dxl_sync_write_torque_enable(
    servo_ids: list[int] | tuple[int, ...],
    *,
    enable: bool = False,
    start_addr: int = 64,  # Torque Enable (1 byte) on XC330-T288-T
) -> bytes:
    """Build a valid Dynamixel Protocol 2.0 SyncWrite (0x83) Torque Enable=0/1 packet (E-Stop safe!)."""
    raw_body = bytearray([0x83])
    raw_body.extend(struct.pack("<HH", start_addr, 1))
    val = 1 if enable else 0
    for sid in sorted(servo_ids):
        raw_body.extend(struct.pack("<BB", int(sid) & 0xFF, val))
    stuffed_body = _dxl_byte_stuff(bytes(raw_body))
    length = len(stuffed_body) + 2
    header_and_body = bytes([0xFF, 0xFF, 0xFD, 0x00, 0xFE]) + struct.pack("<H", length) + stuffed_body
    return header_and_body + struct.pack("<H", dxl_crc16(header_and_body))


def pack_dxl_sync_read_present_pos(
    servo_ids: list[int] | tuple[int, ...],
    *,
    start_addr: int = 132,  # Present Position (4 bytes) on XC330-T288-T
    data_len: int = 4,
) -> bytes:
    """Build a Dynamixel Protocol 2.0 SyncRead (0x82) packet for reading hand joint positions."""
    raw_body = bytearray([0x82])
    raw_body.extend(struct.pack("<HH", start_addr, data_len))
    for sid in servo_ids:
        raw_body.append(int(sid) & 0xFF)
    stuffed_body = _dxl_byte_stuff(bytes(raw_body))
    length = len(stuffed_body) + 2
    header_and_body = bytes([0xFF, 0xFF, 0xFD, 0x00, 0xFE]) + struct.pack("<H", length) + stuffed_body
    return header_and_body + struct.pack("<H", dxl_crc16(header_and_body))


@dataclass(frozen=True)
class DXLStatusPacket:
    servo_id: int
    error: int
    params: bytes


def verify_dxl_packet_crc(packet: bytes) -> bool:
    if len(packet) < 10 or packet[:4] != b"\xff\xff\xfd\x00":
        return False
    pkt_len = struct.unpack("<H", packet[5:7])[0]
    if pkt_len != len(packet) - 7:
        return False
    expected = struct.unpack("<H", packet[-2:])[0]
    return dxl_crc16(packet[:-2]) == expected


def parse_dxl_status_packet(packet: bytes) -> DXLStatusPacket:
    """Validate framing, length & CRC-16/IBM and parse a Dynamixel Protocol 2.0 Status Packet (0x55)."""
    if not verify_dxl_packet_crc(packet):
        raise ValueError("Invalid Dynamixel 2.0 Status Packet framing/length/CRC")
    servo_id = packet[4]
    unstuffed = _dxl_byte_unstuff(packet[7:-2])
    if len(unstuffed) < 2 or unstuffed[0] != 0x55:
        raise ValueError("Not a Dynamixel 2.0 Status Packet (expected inst=0x55)")
    return DXLStatusPacket(servo_id=servo_id, error=unstuffed[1], params=unstuffed[2:])


# ---------------------------------------------------------------------------
# 3. JBD 200A 13S BMS Binary UART Codec (0xDD 0xA5 0x03 & 0x04)
# ---------------------------------------------------------------------------
def build_jbd_basic_info_query() -> bytes:
    return bytes([0xDD, 0xA5, 0x03, 0x00, 0xFF, 0xFD, 0x77])


def build_jbd_cell_voltages_query() -> bytes:
    return bytes([0xDD, 0xA5, 0x04, 0x00, 0xFF, 0xFC, 0x77])


@dataclass(frozen=True)
class JBDBasicInfo:
    pack_voltage_v: float
    pack_current_a: float
    soc_pct: float
    protection_flags: int
    ovp_fault: bool
    uvp_fault: bool
    otp_fault: bool
    ocp_charge_fault: bool
    ocp_discharge_fault: bool
    short_circuit_fault: bool
    ic_error_fault: bool
    mos_lock_fault: bool
    charge_mos_on: bool
    discharge_mos_on: bool
    ntc_temps_c: tuple[float, ...]


def encode_jbd_basic_info_response(
    *,
    pack_voltage_v: float,
    pack_current_a: float,
    soc_pct: int,
    protection_flags: int = 0,
    mos_ctrl: int = 0x03,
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
    cells = 13
    n_ntc = len(ntc_temps_c)
    body = bytearray(
        struct.pack(
            ">HhHHHHHHBBBBBB",
            v_u16, a_i16, rem_cap, nom_cap, cycles, prod_date, bal_lo, bal_hi,
            (protection_flags >> 8) & 0xFF, protection_flags & 0xFF,
            sw_ver, max(0, min(100, int(soc_pct))), mos_ctrl & 0xFF, cells,
        )
    )
    body.append(n_ntc)
    for tc in ntc_temps_c:
        body.extend(struct.pack(">H", int(round(tc * 10.0 + 2731.0))))
    length = len(body)
    chk = (0x10000 - (0x00 + length + sum(body))) & 0xFFFF
    return bytes([0xDD, 0x03, 0x00, length]) + bytes(body) + struct.pack(">H", chk) + bytes([0x77])


def parse_jbd_basic_info_response(frame: bytes) -> JBDBasicInfo:
    """Validate checksum & bounds and parse JBD 200A 13S BMS 0x03 UART response."""
    if len(frame) < 30 or frame[0] != 0xDD or frame[1] != 0x03 or frame[-1] != 0x77:
        raise ValueError("Invalid JBD BMS frame framing or truncated length")
    status = frame[2]
    length = frame[3]
    if status != 0x00 or length < 23 or len(frame) != 4 + length + 3:
        raise ValueError(f"Invalid JBD BMS status={status} or length={length}")
    body = frame[4 : 4 + length]
    rx_chk = struct.unpack(">H", frame[4 + length : 6 + length])[0]
    calc_chk = (0x10000 - (status + length + sum(body))) & 0xFFFF
    if rx_chk != calc_chk:
        raise ValueError(f"JBD BMS checksum mismatch: rx=0x{rx_chk:04x} calc=0x{calc_chk:04x}")
    n_ntc = body[22]
    if len(body) < 23 + 2 * n_ntc:
        raise ValueError(f"Truncated JBD BMS NTC payload: need {23 + 2 * n_ntc}B, got {len(body)}B")
    v_u16, a_i16 = struct.unpack(">Hh", body[0:4])
    prot = struct.unpack(">H", body[16:18])[0]
    soc = float(body[19])
    mos_ctrl = body[20]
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
        ocp_charge_fault=bool(prot & 0x0100),
        ocp_discharge_fault=bool(prot & 0x0200),
        short_circuit_fault=bool(prot & 0x0400),
        ic_error_fault=bool(prot & 0x0800),
        mos_lock_fault=bool(prot & 0x1000),
        charge_mos_on=bool(mos_ctrl & 0x01),
        discharge_mos_on=bool(mos_ctrl & 0x02),
        ntc_temps_c=tuple(temps),
    )


# ---------------------------------------------------------------------------
# 4. STM32G4 50 ms Watchdog TX Heartbeat + RX Status Frame (16 bytes + CRC-16/CCITT)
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


@dataclass(frozen=True)
class STM32StatusRX:
    seq: int
    estop_latched: bool
    precharge_closed: bool
    charger_plugged: bool
    regen_ovp_active: bool
    watchdog_tripped: bool
    dew_point_c: float
    ambient_rh_pct: float


def pack_stm32_heartbeat(hb: STM32Heartbeat) -> bytes:
    """Pack exact 16-byte STM32G4 50 ms watchdog TX frame (`<2sBHIBBBH2s`)."""
    head = struct.pack(
        "<2sBHIBBB",
        b"\xaa\x55",
        hb.seq & 0xFF,
        hb.flags & 0xFFFF,
        hb.monotonic_ms & 0xFFFFFFFF,
        hb.l0_health & 0xFF,
        hb.fan_pwm & 0xFF,
        0,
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


def pack_stm32_status(st: STM32StatusRX) -> bytes:
    """Pack exact 16-byte STM32G4 RX safety status frame (`0x55 0xAA`)."""
    bits = (
        (1 if st.estop_latched else 0)
        | (2 if st.precharge_closed else 0)
        | (4 if st.charger_plugged else 0)
        | (8 if st.regen_ovp_active else 0)
        | (16 if st.watchdog_tripped else 0)
    )
    dp_i16 = int(round(st.dew_point_c * 10.0))
    rh_u16 = int(round(st.ambient_rh_pct * 10.0))
    head = struct.pack("<2sBBhH4s", b"\x55\xaa", st.seq & 0xFF, bits, dp_i16, rh_u16, b"\x00\x00\x00\x00")
    crc = crc16_ccitt(head)
    return head + struct.pack("<H2s", crc, b"\r\n")


def unpack_stm32_status(frame: bytes) -> STM32StatusRX:
    """Validate CRC-16/CCITT and parse exact 16-byte STM32G4 safety status frame."""
    if len(frame) != 16 or frame[:2] != b"\x55\xaa" or frame[14:16] != b"\r\n":
        raise ValueError("Invalid STM32 status frame framing")
    _, seq, bits, dp_i16, rh_u16, _rsv, rx_crc, _ = struct.unpack("<2sBBhH4sH2s", frame)
    if crc16_ccitt(frame[:12]) != rx_crc:
        raise ValueError("STM32 status CRC-16/CCITT mismatch")
    return STM32StatusRX(
        seq=seq,
        estop_latched=bool(bits & 1),
        precharge_closed=bool(bits & 2),
        charger_plugged=bool(bits & 4),
        regen_ovp_active=bool(bits & 8),
        watchdog_tripped=bool(bits & 16),
        dew_point_c=round(dp_i16 * 0.1, 1),
        ambient_rh_pct=round(rh_u16 * 0.1, 1),
    )

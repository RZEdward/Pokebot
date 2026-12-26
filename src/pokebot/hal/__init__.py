"""Layer 0 — Hardware Abstraction Layer, CAN/DXL/BMS Codecs, Connectivity & HAL Factory."""

from .actuator_specs import ACTUATOR_SPEC_BY_JOINT, DEFAULT_NEUTRAL_Q, actuator_limits_for_joint
from .bms_estop import BMSEstopSupervisor, SafetyAction
from .connectivity import ConnectivityManager, ConnectivityStatus, ConnectivityTier, LinkProbe
from .factory import create_hal
from .interface import (
    ControlMode,
    IMUReading,
    JointCommand,
    JointState,
    POSTCheckItem,
    POSTReport,
    PowerBMSState,
    RobotHAL,
    RobotObservation,
)
from .mujoco_hal import MuJoCoRobotHAL
from .robstride_can import CANChannelConfig, RobStrideCANHAL, pack_mit_command, unpack_mit_feedback
from .wire_codecs import (
    DXLStatusPacket,
    JBDBasicInfo,
    ROBSTRIDE_SCALES,
    RobStrideFeedback,
    STM32Heartbeat,
    STM32StatusRX,
    ankle_joint_to_pushrods,
    ankle_torque_to_pushrod_torques,
    build_jbd_basic_info_query,
    build_jbd_cell_voltages_query,
    crc16_ccitt,
    dxl_crc16,
    dxl_rad_to_ticks,
    dxl_ticks_to_rad,
    encode_jbd_basic_info_response,
    pack_dxl_sync_read_present_pos,
    pack_dxl_sync_write_goal_pos,
    pack_dxl_sync_write_torque_enable,
    pack_robstride_disable,
    pack_robstride_enable,
    pack_robstride_mit,
    pack_robstride_set_mode,
    pack_robstride_zero_encoder,
    pack_stm32_heartbeat,
    pack_stm32_status,
    parse_dxl_status_packet,
    parse_jbd_basic_info_response,
    pushrod_torques_to_ankle_torque,
    pushrods_to_ankle_joint,
    unpack_robstride_feedback,
    unpack_stm32_heartbeat,
    unpack_stm32_status,
    verify_dxl_packet_crc,
)

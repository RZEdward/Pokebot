"""Layer 2 — Perception, World I/O, Sensor Fusion, Stimulus Matrix, BT & Navigation."""

from .action_chainer import ActionChainer, ChainExecutionReport, ChainStep, ChainStepResult
from .apartment_nav import (
    MuJoCoCameraRenderer,
    OccupancyGrid2D,
    RaycastSweepResult,
    raycast_multiwave_clearance,
    render_apartment_nav_overlay,
)
from .behavior_tree import BehaviorPriority, BTDecision, PendingCommand, PriorityBehaviorTree
from .sensor_fusion import CarryState, SensorFusionEngine, SensorTimestamps, TeleopInput, WorldState
from .stimulus_matrix import StimulusConstraints, StimulusResponseMatrix, StimulusRuleHit
from .street_follower import (
    CompanionMode,
    LidarScan,
    LocalObstacleAvoidance,
    ScenarioResult,
    StreetCompanionController,
    StreetHealthTelemetry,
    StreetSafetyConfig,
    ThermalTelemetry,
    UWBEstimate,
    UWBTrackerFilter,
    VelocityCommand,
    simulate_street_follow_scenario,
)
from .vision_health import LensHealthReport, VisionHealthMonitor
from .world_io import (
    FootSoleState,
    MultiWaveClearance,
    SurfaceClass,
    TactileAssessment,
    TactileFingerSample,
    WorldIOHub,
    classify_touched_surface,
    compute_foot_sole_state,
)

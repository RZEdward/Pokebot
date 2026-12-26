"""Layer 4 Homeostatic Autonomous 'Free Will' Drive Scheduler (`free_will_loop.py`).

Maintains internal companion drives (`curiosity`, `social_affinity`, `battery_hunger`,
`thermal_comfort`) and proposes self-initiated idle behaviors (`PendingCommand` with
`layer_origin="LAYER4_FREE_WILL"`).

Strictly fail-closed & safety-bounded:
  - Emits `None` whenever `capabilities.is_enabled("l4_autonomous_free_will")` is False.
  - Suppresses roaming during quiet hours, privacy mode, or low battery (auto-proposes docking).
  - Never enters geofenced private rooms (`master_bedroom`, `bathroom`).
  - Every proposal STILL passes through Layer 2 `PriorityBehaviorTree` before any joint moves!
"""

from __future__ import annotations

from dataclasses import dataclass

from pokebot.autonomy.behavior_tree import PendingCommand
from pokebot.common.capabilities import CapabilityRegistry
from pokebot.autonomy.sensor_fusion import WorldState


@dataclass
class HomeostaticDrives:
    curiosity: float = 0.55       # 0..1 (rises when idle in one room)
    social_affinity: float = 0.50 # 0..1 (rises when owner nearby or quiet for long time)
    battery_hunger: float = 0.15  # 0..1 (1 - soc/100)
    thermal_fatigue: float = 0.10 # 0..1 (rises above 65 C)


class FreeWillDriveLoop:
    """Homeostatic drive engine proposing safe self-initiated companion behaviors."""

    SAFE_ROAM_ROOMS: tuple[str, ...] = ("living_room", "hallway", "study_desk", "kitchen")

    def __init__(self, capabilities: CapabilityRegistry) -> None:
        self.capabilities = capabilities
        self.drives = HomeostaticDrives()
        self._room_idx = 0
        self._proposal_seq = 0

    def update_drives(self, state: WorldState, *, idle_seconds: float = 10.0) -> HomeostaticDrives:
        self.drives.battery_hunger = max(0.0, min(1.0, 1.0 - state.battery_soc_pct / 100.0))
        self.drives.thermal_fatigue = max(0.0, min(1.0, (state.peak_motor_temp_c - 40.0) / 50.0))
        self.drives.curiosity = min(1.0, self.drives.curiosity + 0.01 * idle_seconds)
        if state.clearances.thermal_person_dist_m < 2.2:
            self.drives.social_affinity = min(1.0, self.drives.social_affinity + 0.12)
        return self.drives

    def propose_next_action(self, state: WorldState, *, idle_seconds: float = 15.0) -> PendingCommand | None:
        """Return a `PendingCommand` proposal if `l4_autonomous_free_will` is enabled, else None."""
        self.update_drives(state, idle_seconds=idle_seconds)
        if not self.capabilities.is_enabled("l4_autonomous_free_will"):
            return None
        if state.quiet_hours_active or state.privacy_mode or state.charger_connected:
            return None

        self._proposal_seq += 1
        cid = f"fw_{self._proposal_seq}"

        # 1. Self-preservation: proactively head to charging dock below 22%
        if state.battery_soc_pct < 22.0:
            return PendingCommand(
                command_id=cid,
                skill_or_action="auto_dock_rth",
                layer_origin="LAYER4_FREE_WILL",
                target_room="charging_dock",
                vx_mps=0.35,
            )

        # 2. Social greeting when owner/person enters room
        if self.drives.social_affinity >= 0.70 and state.clearances.thermal_person_dist_m < 2.5:
            self.drives.social_affinity = 0.35
            return PendingCommand(
                command_id=cid,
                skill_or_action="wave",
                layer_origin="LAYER4_FREE_WILL",
                target_room=state.current_room,
            )

        # 3. Gentle apartment exploration strictly avoiding private geofenced rooms
        if self.drives.curiosity >= 0.65 and self.drives.thermal_fatigue < 0.60:
            private_rooms = self.capabilities.private_geofence_rooms()
            candidates = [r for r in self.SAFE_ROAM_ROOMS if r not in private_rooms and r != state.current_room]
            if candidates:
                next_room = candidates[self._room_idx % len(candidates)]
                self._room_idx += 1
                self.drives.curiosity = 0.30
                return PendingCommand(
                    command_id=cid,
                    skill_or_action="walk_omni",
                    layer_origin="LAYER4_FREE_WILL",
                    target_room=next_room,
                    vx_mps=0.35,
                )

        return None

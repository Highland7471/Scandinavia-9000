"""Read-only heating curve recommendations."""

from dataclasses import dataclass
from math import isfinite
from typing import Sequence


@dataclass(frozen=True)
class Room:
    """A thermostat's temperatures and observed heating time."""

    entity_id: str
    current: float
    target: float
    hvac_action: str | None
    heating_seconds: float
    coverage_seconds: float

    @property
    def heating_fraction(self) -> float:
        """Return the share of the observation window spent heating."""
        return self.heating_seconds / self.coverage_seconds


@dataclass(frozen=True)
class Recommendation:
    """A single suggested change, never applied automatically."""

    slope: float
    direction: str
    mode: str
    priority_room: str
    priority_heating_fraction: float


def recommend(
    slope: float,
    rooms: Sequence[Room],
    *,
    room_temperature_guardrail: float = 2.0,
    target_heating_fraction: float = 0.9,
) -> Recommendation:
    """Adjust the curve for the room with the greatest heating demand."""
    if not isfinite(slope) or not rooms:
        raise ValueError("A finite slope and at least one room are required")
    if (
        isinstance(room_temperature_guardrail, bool)
        or not isfinite(room_temperature_guardrail)
        or room_temperature_guardrail < 0
    ):
        raise ValueError("The room temperature guardrail must be finite and non-negative")
    if not 0 <= target_heating_fraction <= 1:
        raise ValueError("The target heating fraction must be between zero and one")
    if any(not isfinite(room.current) or not isfinite(room.target) for room in rooms):
        raise ValueError("Room temperatures must be finite")
    if any(
        not isfinite(room.heating_seconds)
        or not isfinite(room.coverage_seconds)
        or room.coverage_seconds <= 0
        or room.heating_seconds < 0
        or room.heating_seconds > room.coverage_seconds
        or room.hvac_action not in ("idle", "heating")
        for room in rooms
    ):
        raise ValueError("Rooms need valid heating history and thermostat actions")
    priority_room = max(
        rooms,
        key=lambda room: (room.heating_fraction, room.target - room.current),
    )
    priority_error = priority_room.current - priority_room.target
    if priority_error < -0.5:
        direction = "raise"
    elif priority_error > 0.5 or priority_room.heating_fraction < target_heating_fraction:
        direction = "lower"
    else:
        direction = "hold"

    if direction == "lower" and any(
        room.entity_id != priority_room.entity_id
        and room.current - room.target < -room_temperature_guardrail
        for room in rooms
    ):
        direction = "hold"

    adjustment = {"raise": 1, "lower": -1, "hold": 0}[direction]
    return Recommendation(
        slope + adjustment,
        direction,
        "heating_duty_cycle",
        priority_room.entity_id,
        priority_room.heating_fraction,
    )

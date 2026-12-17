"""Gather configured inputs for read-only recommendations."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from functools import partial
import logging
import math
from typing import Any, TYPE_CHECKING

from homeassistant.components.recorder.history import get_significant_states
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import (
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .config_flow import (
    CALCULATION_INTERVAL,
    OUTDOOR,
    ROOM_LEVEL,
    SLOPE,
    SUPPLY,
    THERMOSTATS,
)
from .const import (
    DEFAULT_ROOM_TEMPERATURE_GUARDRAIL,
    DOMAIN,
    MAX_HEATING_HISTORY_HOURS,
    ROOM_TEMPERATURE_GUARDRAIL,
    TARGET_HEATING_FRACTION,
)
from .curve_optimizer import Recommendation, Room, recommend
from .heating_history import HeatingHistory, VALID_ACTIONS

_LOGGER = logging.getLogger(__name__)

if TYPE_CHECKING:
    from .alarm_history_manager import AlarmHistoryManager
    from .modbus_coordinator import ModbusCoordinator


@dataclass(frozen=True)
class CurveData:
    """A snapshot and its recommendation, if the inputs are complete."""

    recommendation: Recommendation | None
    issues: list[str]
    rooms: list[Room]
    outdoor: float | None
    supply: float | None
    slope: float | None
    room_level: float | None
    calculation_interval_hours: float
    room_temperature_guardrail: float | None
    heating_history_coverage_hours: dict[str, float]


def _number(value: Any) -> float | None:
    """Accept only finite numeric states."""
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (ValueError, TypeError):
        return None
    return result if math.isfinite(result) else None


class CurveCoordinator(DataUpdateCoordinator[CurveData]):
    """Read inputs and calculate advice without writing to devices."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.modbus: ModbusCoordinator | None = None
        self.alarm_history: AlarmHistoryManager | None = None
        self.modbus_startup_task: asyncio.Task[None] | None = None
        self.settings = {**entry.data, **entry.options}
        interval_hours = _number(self.settings.get(CALCULATION_INTERVAL, 48))
        if interval_hours is None or interval_hours not in (24, 48, 72):
            raise ValueError("Calculation interval must be 24, 48, or 72 hours")
        self.calculation_interval_hours = interval_hours
        self.thermostat_ids = list(self.settings.get(THERMOSTATS, []))
        self.input_entity_ids = [
            entity_id
            for entity_id in (
                self.settings.get(key) for key in (OUTDOOR, SUPPLY, SLOPE, ROOM_LEVEL)
            )
            if isinstance(entity_id, str) and entity_id
        ]
        self.tracked_entity_ids = list(
            dict.fromkeys([*self.thermostat_ids, *self.input_entity_ids])
        )
        self.heating_history = HeatingHistory(MAX_HEATING_HISTORY_HOURS * 3600)
        self._thermostats_seen_available: set[str] = set()
        self._history_store = Store(
            hass, 1, f"{DOMAIN}_{entry.entry_id}_heating_history"
        )
        self._history_ready = False
        self._pending_history_events: list[tuple[str, str | None, float]] = []
        super().__init__(
            hass,
            _LOGGER,
            name="Scandinavia 9000",
            config_entry=entry,
            update_interval=timedelta(hours=interval_hours),
        )

    async def async_initialize(self) -> Callable[[], None]:
        """Restore or bootstrap heating history and observe thermostat changes."""
        self.heating_history.restore(await self._history_store.async_load())
        unsubscribe = (
            async_track_state_change_event(
                self.hass, self.tracked_entity_ids, self._handle_state_change
            )
            if self.tracked_entity_ids
            else lambda: None
        )

        history_end = dt_util.utcnow()
        history_end_timestamp = history_end.timestamp()
        imported_timestamps: dict[str, float] = {}
        bootstrapped_entities: set[str] = set()
        if self.thermostat_ids and "recorder" in self.hass.config.components:
            history = await self.hass.async_add_executor_job(
                partial(
                    get_significant_states,
                    self.hass,
                    history_end - timedelta(seconds=self.heating_history.window_seconds),
                    history_end,
                    entity_ids=self.thermostat_ids,
                    include_start_time_state=True,
                    significant_changes_only=False,
                    minimal_response=False,
                )
            )
            for entity_id, states in history.items():
                observations = [
                    self._history_observation(state, history_end_timestamp)
                    for state in states
                ]
                if observations:
                    imported_timestamps[entity_id] = max(
                        timestamp for timestamp, _ in observations
                    )
                    if self.heating_history.import_observations(
                        entity_id, observations, history_end_timestamp
                    ):
                        _LOGGER.debug(
                            "Bootstrapped heating history for %s from Recorder",
                            entity_id,
                        )
                        bootstrapped_entities.add(entity_id)

        for entity_id, action, timestamp in sorted(
            self._pending_history_events, key=lambda event: event[2]
        ):
            if timestamp > imported_timestamps.get(entity_id, float("-inf")):
                self.heating_history.record(entity_id, action, timestamp)

        for entity_id in self.thermostat_ids:
            now = dt_util.utcnow().timestamp()
            state = self.hass.states.get(entity_id)
            if not self._state_available(state):
                continue
            self._thermostats_seen_available.add(entity_id)
            timestamp = self._state_timestamp(state, now)
            if timestamp <= imported_timestamps.get(entity_id, float("-inf")):
                timestamp = now
            if entity_id in bootstrapped_entities:
                self.heating_history.record(entity_id, self._action(state), timestamp)
            else:
                self.heating_history.initialize(
                    entity_id, self._action(state), timestamp
                )
        self._pending_history_events.clear()
        self._history_ready = True
        now = dt_util.utcnow().timestamp()
        await self._history_store.async_save(self.heating_history.as_storage(now))
        unsubscribe_hourly = async_track_time_interval(
            self.hass, self._update_heating_display, timedelta(hours=1)
        )

        def unsubscribe_all() -> None:
            unsubscribe_hourly()
            unsubscribe()

        return unsubscribe_all

    @staticmethod
    def _history_observation(state: Any, fallback: float) -> tuple[float, str | None]:
        """Extract a timestamp and hvac_action from a Recorder state."""
        attributes = (
            state.get("attributes", {})
            if isinstance(state, dict)
            else getattr(state, "attributes", {})
        )
        action = attributes.get("hvac_action") if attributes else None
        return CurveCoordinator._state_timestamp(state, fallback), action

    @staticmethod
    def _state_timestamp(state: Any, fallback: float) -> float:
        """Return a state's last_updated timestamp when available."""
        last_updated = (
            state.get("last_updated")
            if isinstance(state, dict)
            else getattr(state, "last_updated", None)
        )
        timestamp = getattr(last_updated, "timestamp", None)
        return timestamp() if callable(timestamp) else fallback

    @staticmethod
    def _action(state: Any) -> str | None:
        if state is None or state.state in ("unknown", "unavailable"):
            return None
        action = state.attributes.get("hvac_action")
        return action if action in VALID_ACTIONS else None

    @staticmethod
    def _state_available(state: Any) -> bool:
        """Return whether a state can provide current thermostat inputs."""
        return state is not None and state.state not in ("unknown", "unavailable")

    @callback
    def _handle_state_change(self, event: Any) -> None:
        entity_id = event.data.get("entity_id")
        if entity_id not in self.tracked_entity_ids:
            return
        new_state = event.data.get("new_state")
        if entity_id in self.thermostat_ids:
            was_available = entity_id in self._thermostats_seen_available
            is_available = self._state_available(new_state)
            if is_available:
                self._thermostats_seen_available.add(entity_id)
            should_record = is_available or was_available
            if should_record:
                action = self._action(new_state)
                now = self._state_timestamp(new_state, dt_util.utcnow().timestamp())
                if not self._history_ready:
                    self._pending_history_events.append((entity_id, action, now))
                elif self.heating_history.record(entity_id, action, now):
                    self._history_store.async_delay_save(
                        lambda: self.heating_history.as_storage(
                            dt_util.utcnow().timestamp()
                        ),
                        1,
                    )

        if self.data is not None and self.data.recommendation is None:
            self.hass.async_create_task(self.async_request_refresh())

    @callback
    def _update_heating_display(self, now: datetime) -> None:
        """Publish current heating history without recalculating the advice."""
        if self.data is None:
            return
        rooms, coverage_hours, _ = self._collect_rooms(now.timestamp())
        self.data = replace(
            self.data, rooms=rooms, heating_history_coverage_hours=coverage_hours
        )
        # async_set_updated_data would reschedule the recommendation refresh.
        self.async_update_listeners()

    def _collect_rooms(
        self, now: float
    ) -> tuple[list[Room], dict[str, float], list[str]]:
        """Collect valid rooms for the configured heating-history window."""
        issues: list[str] = []
        rooms: list[Room] = []
        coverage_hours: dict[str, float] = {}
        thermostat_ids = self.thermostat_ids

        if not thermostat_ids:
            issues.append("thermostats_not_configured")
        for entity_id in thermostat_ids:
            state = self.hass.states.get(entity_id)
            if not self._state_available(state):
                issues.append(f"thermostat_unavailable:{entity_id}")
                if entity_id in self._thermostats_seen_available:
                    if self.heating_history.record(entity_id, None, now):
                        self._history_store.async_delay_save(
                            lambda: self.heating_history.as_storage(
                                dt_util.utcnow().timestamp()
                            ),
                            1,
                        )
                continue
            self._thermostats_seen_available.add(entity_id)
            attrs = state.attributes
            current, target = _number(attrs.get("current_temperature")), _number(attrs.get("temperature"))
            action = self._action(state)
            if self.heating_history.record(entity_id, action, now):
                self._history_store.async_delay_save(
                    lambda: self.heating_history.as_storage(dt_util.utcnow().timestamp()),
                    1,
                )
            if attrs.get("temperature_unit") != "°C" or current is None or target is None:
                issues.append(f"thermostat_temperature_invalid:{entity_id}")
                continue
            if action is None:
                issues.append(f"thermostat_action_unavailable:{entity_id}")
                continue
            metrics = self.heating_history.metrics(
                entity_id, now, require_full_window=False,
                window_seconds=self.calculation_interval_hours * 3600,
            )
            if metrics is None:
                issues.append(f"thermostat_heating_history_unavailable:{entity_id}")
                continue
            coverage_hours[entity_id] = metrics.coverage_seconds / 3600
            if self.heating_history.metrics(
                entity_id, now, window_seconds=self.calculation_interval_hours * 3600
            ) is None:
                issues.append(f"thermostat_heating_history_incomplete:{entity_id}")
                continue
            rooms.append(Room(
                entity_id,
                current,
                target,
                action,
                metrics.heating_seconds,
                metrics.coverage_seconds,
            ))
        return rooms, coverage_hours, issues

    async def _async_update_data(self) -> CurveData:
        now = dt_util.utcnow().timestamp()
        rooms, coverage_hours, issues = self._collect_rooms(now)

        def sensor(key: str) -> float | None:
            entity_id = self.settings.get(key)
            state = self.hass.states.get(entity_id) if entity_id else None
            value = _number(state.state) if state else None
            if value is None:
                issues.append(f"input_unavailable:{key}:{entity_id or 'not_configured'}")
            elif key in (OUTDOOR, SUPPLY, ROOM_LEVEL) and state.attributes.get("unit_of_measurement") != "°C":
                issues.append(f"input_unit_invalid:{key}:{entity_id}")
                return None
            return value

        outdoor, supply, slope, room_level = (
            sensor(key) for key in (OUTDOOR, SUPPLY, SLOPE, ROOM_LEVEL)
        )

        guardrail = _number(self.settings.get(
            ROOM_TEMPERATURE_GUARDRAIL, DEFAULT_ROOM_TEMPERATURE_GUARDRAIL
        ))
        if guardrail is None or guardrail < 0:
            issues.append("room_temperature_guardrail_invalid")
            guardrail = None

        result = None
        if (rooms and outdoor is not None and supply is not None and slope is not None
                and room_level is not None and guardrail is not None):
            result = recommend(
                slope,
                rooms,
                room_temperature_guardrail=guardrail,
                target_heating_fraction=TARGET_HEATING_FRACTION,
            )
        await self._history_store.async_save(self.heating_history.as_storage(now))
        return CurveData(
            result,
            issues,
            rooms,
            outdoor,
            supply,
            slope,
            room_level,
            self.calculation_interval_hours,
            guardrail,
            coverage_hours,
        )

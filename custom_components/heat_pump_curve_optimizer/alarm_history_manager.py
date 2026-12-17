"""Persist alarm transitions and import available Recorder history."""

from collections.abc import Callable
from datetime import datetime, timedelta
from functools import partial
import logging

from homeassistant.components.recorder import get_instance
from homeassistant.components.recorder.history import get_significant_states
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .alarm_history import AlarmHistory
from .alarm_registers import ALARMS
from .const import DOMAIN
from .modbus_coordinator import ModbusCoordinator

_LOGGER = logging.getLogger(__name__)


class AlarmHistoryManager:
    """Track confirmed transitions from the direct Modbus coordinator."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, coordinator: ModbusCoordinator
    ) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self.history = AlarmHistory()
        self._store = Store(hass, 1, f"{DOMAIN}_{entry.entry_id}_alarm_history")
        self._ready = False
        self._initialized = False
        self._history_end = dt_util.utcnow()
        self._pending: list[tuple[datetime, dict[int, bool | None]]] = []
        self._unsubscribe: Callable[[], None] | None = None

    @property
    def ready(self) -> bool:
        """Return whether persisted alarm history has been loaded."""
        return self._initialized

    def _snapshot(self) -> dict[int, bool | None]:
        data = self.coordinator.data or {}
        available = self.coordinator.last_update_success
        snapshot = {}
        for alarm in ALARMS:
            value = data.get(alarm.name)
            snapshot[alarm.address + 1] = value if available and isinstance(value, bool) else None
        return snapshot

    async def async_initialize(self) -> None:
        saved = await self._store.async_load()
        if saved is not None and not isinstance(saved, dict):
            raise ValueError("Invalid persisted alarm history")
        saved_events = (saved or {}).get("recent", [])
        if not isinstance(saved_events, list):
            raise ValueError("Invalid persisted alarm events")

        self._unsubscribe = self.coordinator.async_add_listener(self._handle_update)
        first_time = dt_util.utcnow()
        first_snapshot = self._snapshot()
        initialized = False
        try:
            if "recorder" in self.hass.config.components:
                registry = er.async_get(self.hass)
                entity_alarms = {}
                for alarm in ALARMS:
                    unique_id = (
                        f"{DOMAIN}_{self.coordinator.identity}_"
                        f"{alarm.kind}_{alarm.address}"
                    )
                    entity_id = registry.async_get_entity_id(
                        "binary_sensor", DOMAIN, unique_id
                    )
                    if entity_id:
                        entity_alarms[entity_id] = alarm
                if entity_alarms:
                    recorder = get_instance(self.hass)
                    days = min(recorder.keep_days + 1, 365) if recorder.auto_purge else 365
                    states = await self.hass.async_add_executor_job(
                        partial(
                            get_significant_states,
                            self.hass,
                            self._history_end - timedelta(days=days),
                            self._history_end,
                            entity_ids=list(entity_alarms),
                            include_start_time_state=True,
                            significant_changes_only=False,
                            minimal_response=False,
                        )
                    )
                    for entity_id, observations in states.items():
                        alarm = entity_alarms.get(entity_id)
                        if alarm is None:
                            continue
                        for item in observations:
                            timestamp = getattr(item, "last_changed", None)
                            state = getattr(item, "state", None)
                            if not isinstance(timestamp, datetime):
                                _LOGGER.warning("Skipping alarm history without timestamp for %s", entity_id)
                                continue
                            value = True if state == "on" else False if state == "off" else None
                            self.history.observe(alarm.address + 1, value, timestamp)
            else:
                _LOGGER.warning("Recorder is unavailable; earlier alarm history cannot be imported")

            self.history.merge_recent(saved_events)
            for address, state in first_snapshot.items():
                previous = self.history.states.get(address)
                if previous is not None and previous is not state:
                    self.history.observe(address, None, first_time)
            self._apply(first_snapshot, first_time)
            for timestamp, snapshot in self._pending:
                self._apply(snapshot, timestamp)
            self._pending.clear()
            self._ready = True
            await self._store.async_save({"recent": self.history.recent})
            self._initialized = True
            initialized = True
        finally:
            if not initialized and self._unsubscribe:
                self._ready = False
                self._unsubscribe()
                self._unsubscribe = None

    def _apply(self, snapshot: dict[int, bool | None], timestamp: datetime) -> None:
        changed = False
        for address, value in snapshot.items():
            changed = self.history.observe(address, value, timestamp) or changed
        if changed and self._ready:
            self._store.async_delay_save(lambda: {"recent": self.history.recent}, 1)

    def _handle_update(self) -> None:
        snapshot = self._snapshot()
        timestamp = dt_util.utcnow()
        if not self._ready:
            self._pending.append((timestamp, snapshot))
            return
        self._apply(snapshot, timestamp)

    def close(self) -> None:
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None

    async def async_shutdown(self) -> None:
        self.close()
        await self._store.async_save({"recent": self.history.recent})

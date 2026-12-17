"""Verify Recorder import, persistent alarm history and communication gaps."""

import importlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
START = datetime(2026, 12, 13, tzinfo=timezone.utc)


class FakeStore:
    data = None

    def __init__(self, *_args):
        pass

    async def async_load(self):
        return self.data

    async def async_save(self, data):
        FakeStore.data = data

    def async_delay_save(self, callback, _delay):
        FakeStore.data = callback()


def load_manager(recorder_states):
    package = ModuleType("_alarm_manager_test")
    package.__path__ = [str(ROOT)]
    recorder = ModuleType("homeassistant.components.recorder")
    recorder.get_instance = lambda _hass: SimpleNamespace(keep_days=10, auto_purge=True)
    history = ModuleType("homeassistant.components.recorder.history")
    history.get_significant_states = lambda *_args, **_kwargs: recorder_states
    config = ModuleType("homeassistant.config_entries")
    config.ConfigEntry = object
    core = ModuleType("homeassistant.core")
    core.HomeAssistant = object
    helpers = ModuleType("homeassistant.helpers")
    registry = ModuleType("homeassistant.helpers.entity_registry")
    registry.async_get = lambda _hass: SimpleNamespace(
        async_get_entity_id=lambda _domain, _platform, unique_id:
            "binary_sensor.vp_larm_101" if unique_id.endswith("_discrete_100") else None
    )
    storage = ModuleType("homeassistant.helpers.storage")
    storage.Store = FakeStore
    util = ModuleType("homeassistant.util")
    dt = ModuleType("homeassistant.util.dt")
    dt.utcnow = lambda: START + timedelta(minutes=10)
    modbus = ModuleType("_alarm_manager_test.modbus_coordinator")
    modbus.ModbusCoordinator = object
    modules = {
        "_alarm_manager_test": package,
        "_alarm_manager_test.modbus_coordinator": modbus,
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.components": ModuleType("homeassistant.components"),
        "homeassistant.components.recorder": recorder,
        "homeassistant.components.recorder.history": history,
        "homeassistant.config_entries": config,
        "homeassistant.core": core,
        "homeassistant.helpers": helpers,
        "homeassistant.helpers.entity_registry": registry,
        "homeassistant.helpers.storage": storage,
        "homeassistant.util": util,
        "homeassistant.util.dt": dt,
    }
    with patch.dict(sys.modules, modules):
        return importlib.import_module("_alarm_manager_test.alarm_history_manager")


class AlarmHistoryManagerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        FakeStore.data = None
        self.module = load_manager({
            "binary_sensor.vp_larm_101": [
                SimpleNamespace(state="off", last_changed=START),
                SimpleNamespace(state="on", last_changed=START + timedelta(minutes=1)),
                SimpleNamespace(state="off", last_changed=START + timedelta(minutes=2)),
                SimpleNamespace(state="on", last_changed=START + timedelta(minutes=3)),
            ],
        })
        self.coordinator = SimpleNamespace(
            data={"VP_LARM_101": False}, identity="pump:502:127",
            last_update_success=True,
        )
        self.unsubscribe = Mock()
        self.coordinator.async_add_listener = Mock(return_value=self.unsubscribe)
        self.hass = SimpleNamespace(
            config=SimpleNamespace(components={"recorder"}),
            async_add_executor_job=AsyncMock(side_effect=lambda job: job()),
        )
        self.manager = self.module.AlarmHistoryManager(
            self.hass, SimpleNamespace(entry_id="pump"), self.coordinator
        )

    async def test_import_persist_restart_and_gap(self):
        await self.manager.async_initialize()
        events = self.manager.history.recent
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["cleared"], (START + timedelta(minutes=2)).isoformat())
        self.assertEqual(FakeStore.data["recent"], events)

        self.coordinator.data["VP_LARM_101"] = True
        with patch.object(self.module.dt_util, "utcnow", return_value=START + timedelta(minutes=11)):
            self.manager._handle_update()
        self.assertEqual(self.manager.history.active[101], (START + timedelta(minutes=11)).isoformat())
        self.coordinator.last_update_success = False
        self.manager._handle_update()
        self.coordinator.last_update_success = True
        self.coordinator.data["VP_LARM_101"] = False
        self.manager._handle_update()
        self.assertEqual(len(self.manager.history.recent), 1)

        self.coordinator.data["VP_LARM_101"] = True
        self.manager._handle_update()
        self.coordinator.data["VP_LARM_101"] = False
        with patch.object(self.module.dt_util, "utcnow", return_value=START + timedelta(minutes=12)):
            self.manager._handle_update()
        self.assertEqual(len(FakeStore.data["recent"]), 2)
        await self.manager.async_shutdown()
        self.unsubscribe.assert_called_once()

        restarted = self.module.AlarmHistoryManager(
            self.hass, SimpleNamespace(entry_id="pump"), self.coordinator
        )
        await restarted.async_initialize()
        self.assertEqual(len(restarted.history.recent), 2)
        await restarted.async_shutdown()

    async def test_updates_during_recorder_import_are_replayed(self):
        async def import_with_updates(job):
            self.coordinator.data["VP_LARM_101"] = True
            self.manager._handle_update()
            self.coordinator.data["VP_LARM_101"] = False
            self.manager._handle_update()
            return job()

        self.hass.async_add_executor_job.side_effect = import_with_updates
        await self.manager.async_initialize()
        self.assertEqual(len(self.manager.history.recent), 2)
        self.assertEqual(
            self.manager.history.recent[0]["cleared"],
            (START + timedelta(minutes=10)).isoformat(),
        )
        await self.manager.async_shutdown()

    async def test_no_initial_read_does_not_record_an_alarm_clearance(self):
        self.coordinator.data = None
        await self.manager.async_initialize()
        self.assertTrue(self.manager.ready)
        self.assertEqual(len(self.manager.history.recent), 1)
        self.coordinator.data = {"VP_LARM_101": False}
        self.manager._handle_update()
        self.assertEqual(len(self.manager.history.recent), 1)
        await self.manager.async_shutdown()

    async def test_import_ends_before_delayed_initialization(self):
        async def capture_import(job):
            self.assertEqual(job.args[2], START + timedelta(minutes=10))
            return job()

        self.hass.async_add_executor_job.side_effect = capture_import
        with patch.object(self.module.dt_util, "utcnow", return_value=START + timedelta(minutes=11)):
            await self.manager.async_initialize()
        await self.manager.async_shutdown()

    async def test_failed_history_save_does_not_mark_history_ready(self):
        with patch.object(self.manager._store, "async_save", side_effect=OSError("disk")):
            with self.assertRaisesRegex(OSError, "disk"):
                await self.manager.async_initialize()
        self.assertFalse(self.manager.ready)
        self.unsubscribe.assert_called_once()


if __name__ == "__main__":
    unittest.main()

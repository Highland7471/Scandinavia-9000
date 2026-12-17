"""Tests for serving the integration's bundled dashboard card."""

import asyncio
import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, call, patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
HAS_AIOHTTP = importlib.util.find_spec("aiohttp") is not None


@unittest.skipUnless(HAS_AIOHTTP, "aiohttp is required for HTTP integration tests")
class FrontendTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        from aiohttp import ClientSession, web

        config_entries = ModuleType("homeassistant.config_entries")
        config_entries.ConfigEntry = object
        core = ModuleType("homeassistant.core")
        core.HomeAssistant = object
        constants = ModuleType("homeassistant.const")
        constants.EVENT_HOMEASSISTANT_STOP = "homeassistant_stop"
        exceptions = ModuleType("homeassistant.exceptions")
        exceptions.ConfigEntryError = type("ConfigEntryError", (Exception,), {})
        exceptions.ConfigEntryNotReady = type("ConfigEntryNotReady", (Exception,), {})
        http = ModuleType("homeassistant.helpers.http")
        http.HomeAssistantView = type("HomeAssistantView", (), {})
        lovelace = ModuleType("homeassistant.components.lovelace")
        lovelace.LOVELACE_DATA = "lovelace"
        lovelace.MODE_STORAGE = "storage"
        resource_module = ModuleType("homeassistant.components.lovelace.resources")
        resource_module.ResourceStorageCollection = SimpleNamespace
        typing = ModuleType("homeassistant.helpers.typing")
        typing.ConfigType = dict
        coordinator = ModuleType("_frontend_test.coordinator")
        coordinator.CurveCoordinator = object
        modules = {
            "homeassistant": ModuleType("homeassistant"),
            "homeassistant.config_entries": config_entries,
            "homeassistant.core": core,
            "homeassistant.const": constants,
            "homeassistant.exceptions": exceptions,
            "homeassistant.components": ModuleType("homeassistant.components"),
            "homeassistant.components.lovelace": lovelace,
            "homeassistant.components.lovelace.resources": resource_module,
            "homeassistant.helpers": ModuleType("homeassistant.helpers"),
            "homeassistant.helpers.http": http,
            "homeassistant.helpers.typing": typing,
            "_frontend_test.coordinator": coordinator,
        }
        spec = importlib.util.spec_from_file_location(
            "_frontend_test", ROOT / "__init__.py",
            submodule_search_locations=[str(ROOT)],
        )
        self.module = importlib.util.module_from_spec(spec)
        modules["_frontend_test"] = self.module
        with patch.dict(sys.modules, modules):
            spec.loader.exec_module(self.module)

        self.resources = SimpleNamespace(
            async_get_info=AsyncMock(),
            async_items=Mock(return_value=[]),
            async_update_item=AsyncMock(),
            async_create_item=AsyncMock(),
        )
        self.lovelace = SimpleNamespace(resource_mode="storage", resources=self.resources)
        hass = SimpleNamespace(
            http=SimpleNamespace(register_view=Mock()),
            data={"lovelace": self.lovelace},
        )
        self.hass = hass
        self.assertTrue(await self.module.async_setup(hass, {}))
        views = [call.args[0] for call in hass.http.register_view.call_args_list]
        self.assertEqual(len(views), 6)
        for view in views:
            self.assertFalse(view.requires_auth)
        app = web.Application()
        for view in views:
            app.router.add_get(view.url, view.get)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        self.url = f"http://127.0.0.1:{port}{self.module.CARD_URL}"
        self.controls_url = f"http://127.0.0.1:{port}{self.module.CONTROLS_CARD_URL}"
        self.alarm_url = f"http://127.0.0.1:{port}{self.module.ALARM_CARD_URL}"
        self.runtime_url = f"http://127.0.0.1:{port}{self.module.RUNTIME_CARD_URL}"
        self.heat_pump_card_url = f"http://127.0.0.1:{port}{self.module.HEAT_PUMP_CARD_URL}"
        self.heat_pump_image_url = f"http://127.0.0.1:{port}{self.module.HEAT_PUMP_IMAGE_URL}"
        self.client = ClientSession()

    async def test_migrates_existing_resource_without_duplicate(self):
        self.resources.async_items.return_value = [
            {"id": "old", "url": "/local/varmekurva-card.js?v=15", "type": "module"},
            {"id": "other", "url": "/local/other.js", "type": "module"},
        ]
        self.resources.async_create_item.reset_mock()
        await self.module.async_setup(self.hass, {})
        self.resources.async_update_item.assert_awaited_once_with(
            "old", {"url": self.module.CARD_URL, "res_type": "module"}
        )
        self.resources.async_create_item.assert_has_awaits(
            [call({"url": self.module.CONTROLS_CARD_URL, "res_type": "module"}),
             call({"url": self.module.ALARM_CARD_URL, "res_type": "module"}),
             call({"url": self.module.RUNTIME_CARD_URL, "res_type": "module"}),
             call({"url": self.module.HEAT_PUMP_CARD_URL, "res_type": "module"})]
        )

    async def test_registers_new_resource_once(self):
        self.resources.async_create_item.assert_has_awaits(
            [
                call({"url": self.module.CARD_URL, "res_type": "module"}),
                call({"url": self.module.CONTROLS_CARD_URL, "res_type": "module"}),
                call({"url": self.module.ALARM_CARD_URL, "res_type": "module"}),
                call({"url": self.module.RUNTIME_CARD_URL, "res_type": "module"}),
                call({"url": self.module.HEAT_PUMP_CARD_URL, "res_type": "module"}),
            ],
            any_order=False,
        )
        self.resources.async_create_item.reset_mock()
        self.resources.async_items.return_value = [
            {"id": "chart", "url": self.module.CARD_URL, "type": "module"},
            {"id": "controls", "url": self.module.CONTROLS_CARD_URL, "type": "module"},
            {"id": "alarm", "url": self.module.ALARM_CARD_URL, "type": "module"},
            {"id": "runtime", "url": self.module.RUNTIME_CARD_URL, "type": "module"},
            {"id": "heat-pump", "url": self.module.HEAT_PUMP_CARD_URL, "type": "module"},
        ]
        await self.module.async_setup(self.hass, {})
        self.resources.async_create_item.assert_not_awaited()
        self.resources.async_update_item.assert_not_awaited()

    async def test_existing_or_ambiguous_resources_are_not_duplicated(self):
        self.resources.async_create_item.reset_mock()
        self.resources.async_items.return_value = [
            {"id": "new", "url": self.module.CARD_URL, "type": "module"},
            {"id": "old", "url": "/local/varmekurva-card.js", "type": "module"},
        ]
        with self.assertLogs(self.module.__name__, level="WARNING"):
            await self.module.async_setup(self.hass, {})
        self.resources.async_create_item.assert_has_awaits(
            [call({"url": self.module.CONTROLS_CARD_URL, "res_type": "module"}),
             call({"url": self.module.ALARM_CARD_URL, "res_type": "module"}),
             call({"url": self.module.RUNTIME_CARD_URL, "res_type": "module"}),
             call({"url": self.module.HEAT_PUMP_CARD_URL, "res_type": "module"})]
        )
        self.resources.async_update_item.assert_not_awaited()

    async def test_yaml_resources_are_not_modified(self):
        self.lovelace.resource_mode = "yaml"
        self.resources.async_create_item.reset_mock()
        with self.assertLogs(self.module.__name__, level="WARNING"):
            await self.module.async_setup(self.hass, {})
        self.resources.async_create_item.assert_not_awaited()
        self.resources.async_update_item.assert_not_awaited()

    async def asyncTearDown(self):
        await self.client.close()
        await self.runner.cleanup()

    async def test_serves_bundled_card_and_requires_revalidation(self):
        async with self.client.get(self.url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertIn("class VarmekurvaCard", await response.text())

    async def test_serves_separate_controls_card(self):
        async with self.client.get(self.controls_url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertIn("class VarmekurvaControlsCard", await response.text())

    async def test_serves_separate_alarm_card(self):
        async with self.client.get(self.alarm_url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertIn("class ScandinaviaAlarmCard", await response.text())

    async def test_serves_separate_runtime_card(self):
        async with self.client.get(self.runtime_url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertIn("class ScandinaviaRuntimeCard", await response.text())

    async def test_serves_heat_pump_card_and_bundled_diagram(self):
        async with self.client.get(self.heat_pump_card_url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertIn("class ScandinaviaHeatPumpCard", await response.text())
        async with self.client.get(self.heat_pump_image_url) as response:
            self.assertEqual(response.status, 200)
            self.assertEqual(response.headers["Cache-Control"], "no-cache")
            self.assertEqual(response.content_type, "image/jpeg")
            self.assertEqual(
                await response.read(),
                (ROOT / "heat-pump-diagram.jpg").read_bytes(),
            )

    async def test_updated_card_is_served_on_revalidation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "varmekurva-card.js"
            path.write_text("first version", encoding="utf-8")
            with patch.object(self.module, "__file__", str(Path(directory) / "__init__.py")):
                async with self.client.get(self.url) as response:
                    old_etag = response.headers["ETag"]
                    self.assertEqual(await response.text(), "first version")
                path.write_text("second version, updated", encoding="utf-8")
                async with self.client.get(
                    self.url, headers={"If-None-Match": old_etag}
                ) as response:
                    self.assertEqual(response.status, 200)
                    self.assertEqual(await response.text(), "second version, updated")

    def entry_context(self, *, enabled=True):
        entry = SimpleNamespace(
            entry_id="pump",
            data={
                "modbus_enabled": enabled,
                "modbus_host": "pump.local",
                "modbus_port": 502,
                "modbus_device_address": 127,
            },
            options={},
            async_on_unload=Mock(),
            add_update_listener=Mock(return_value=lambda: None),
            async_create_background_task=lambda hass, coro, name: asyncio.create_task(coro, name=name),
        )
        self.hass.config_entries = SimpleNamespace(
            async_entries=Mock(return_value=[entry]),
            async_forward_entry_setups=AsyncMock(),
            async_unload_platforms=AsyncMock(return_value=True),
        )
        self.hass.bus = SimpleNamespace(async_listen_once=Mock(return_value=lambda: None))
        curve = SimpleNamespace(
            modbus=None, alarm_history=None, modbus_startup_task=None,
            async_initialize=AsyncMock(return_value=lambda: None),
            async_config_entry_first_refresh=AsyncMock(),
            async_request_refresh=AsyncMock(),
        )
        pump = SimpleNamespace(
            close=Mock(), async_refresh=AsyncMock(), async_update_listeners=Mock()
        )
        module = ModuleType("_frontend_test.modbus_coordinator")
        module.ModbusCoordinator = Mock(return_value=pump)
        return entry, curve, pump, module

    async def test_direct_modbus_setup_and_socket_cleanup_callbacks(self):
        entry, curve, pump, module = self.entry_context()
        history = SimpleNamespace(
            async_initialize=AsyncMock(), async_shutdown=AsyncMock(), close=Mock(),
            ready=True,
        )
        history_module = ModuleType("_frontend_test.alarm_history_manager")
        history_module.AlarmHistoryManager = Mock(return_value=history)
        with patch.object(self.module, "CurveCoordinator", return_value=curve), patch.dict(
            sys.modules, {
                "_frontend_test.modbus_coordinator": module,
                "_frontend_test.alarm_history_manager": history_module,
            }
        ):
            self.assertTrue(await self.module.async_setup_entry(self.hass, entry))
            await curve.modbus_startup_task
        history.async_initialize.assert_awaited_once()
        pump.async_refresh.assert_awaited_once()
        pump.async_update_listeners.assert_called_once()
        curve.async_request_refresh.assert_awaited_once()
        self.assertIs(curve.modbus, pump)
        self.hass.config_entries.async_forward_entry_setups.assert_awaited_once_with(
            entry, ["sensor", "binary_sensor", "climate", "number"]
        )
        callbacks = [call.args[0] for call in entry.async_on_unload.call_args_list]
        self.assertIn(pump.close, callbacks)
        stop_callback = self.hass.bus.async_listen_once.call_args.args[1]
        stop_callback(None)
        pump.close.assert_called_once()
        self.assertTrue(await self.module.async_unload_entry(self.hass, entry))
        history.async_shutdown.assert_awaited_once()
        self.assertNotIn(entry.entry_id, self.hass.data[self.module.DOMAIN])

    async def test_disabled_modbus_preserves_existing_recommendation_mode(self):
        entry, curve, pump, module = self.entry_context(enabled=False)
        with patch.object(self.module, "CurveCoordinator", return_value=curve), patch.dict(
            sys.modules, {"_frontend_test.modbus_coordinator": module}
        ):
            self.assertTrue(await self.module.async_setup_entry(self.hass, entry))
        module.ModbusCoordinator.assert_not_called()
        curve.async_config_entry_first_refresh.assert_awaited_once()

    async def test_yaml_and_duplicate_entries_block_second_connection(self):
        entry, curve, pump, module = self.entry_context()
        self.hass.data[self.module.DOMAIN]["_yaml_modbus_endpoints"] = {("pump.local", 502)}
        with patch.object(self.module, "CurveCoordinator", return_value=curve), patch.dict(
            sys.modules, {"_frontend_test.modbus_coordinator": module}
        ):
            with self.assertRaisesRegex(self.module.ConfigEntryError, "YAML"):
                await self.module.async_setup_entry(self.hass, entry)
            self.hass.data[self.module.DOMAIN]["_yaml_modbus_endpoints"] = set()
            other = SimpleNamespace(entry_id="other", data=entry.data, options={})
            self.hass.config_entries.async_entries.return_value = [entry, other]
            with self.assertRaisesRegex(self.module.ConfigEntryError, "already configured"):
                await self.module.async_setup_entry(self.hass, entry)
        module.ModbusCoordinator.assert_not_called()

    async def test_setup_returns_before_modbus_and_unload_cancels_pending_read(self):
        entry, curve, pump, module = self.entry_context()
        read_started = asyncio.Event()
        read_cancelled = asyncio.Event()

        async def pending_read():
            read_started.set()
            try:
                await asyncio.Event().wait()
            finally:
                read_cancelled.set()

        pump.async_refresh.side_effect = pending_read
        history = SimpleNamespace(
            async_initialize=AsyncMock(), async_shutdown=AsyncMock(), close=Mock(),
            ready=False,
        )
        history_module = ModuleType("_frontend_test.alarm_history_manager")
        history_module.AlarmHistoryManager = Mock(return_value=history)
        with patch.object(self.module, "CurveCoordinator", return_value=curve), patch.dict(
            sys.modules, {
                "_frontend_test.modbus_coordinator": module,
                "_frontend_test.alarm_history_manager": history_module,
            }
        ):
            self.assertTrue(await self.module.async_setup_entry(self.hass, entry))
            await asyncio.wait_for(read_started.wait(), timeout=1)
            self.assertFalse(curve.modbus_startup_task.done())
            self.assertTrue(await self.module.async_unload_entry(self.hass, entry))
        self.assertTrue(read_cancelled.is_set())
        history.async_initialize.assert_not_awaited()
        history.async_shutdown.assert_not_awaited()
        history.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()

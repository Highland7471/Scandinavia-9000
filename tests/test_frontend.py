"""Tests for serving the integration's bundled dashboard card."""

import importlib.util
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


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
        view = hass.http.register_view.call_args.args[0]
        self.assertFalse(view.requires_auth)
        app = web.Application()
        app.router.add_get(view.url, view.get)
        self.runner = web.AppRunner(app)
        await self.runner.setup()
        site = web.TCPSite(self.runner, "127.0.0.1", 0)
        await site.start()
        port = site._server.sockets[0].getsockname()[1]
        self.url = f"http://127.0.0.1:{port}{view.url}"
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
        self.resources.async_create_item.assert_not_awaited()

    async def test_registers_new_resource_once(self):
        self.resources.async_create_item.assert_awaited_once_with(
            {"url": self.module.CARD_URL, "res_type": "module"}
        )
        self.resources.async_create_item.reset_mock()
        self.resources.async_items.return_value = [
            {"id": "new", "url": self.module.CARD_URL, "type": "module"}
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
        self.resources.async_create_item.assert_not_awaited()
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


if __name__ == "__main__":
    unittest.main()

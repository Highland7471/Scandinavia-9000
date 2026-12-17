"""Read-only recommendations for heat pump curves."""

from __future__ import annotations

import asyncio
from contextlib import suppress
import logging
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web
from homeassistant.components.lovelace import LOVELACE_DATA, MODE_STORAGE
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryError
from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.helpers.http import HomeAssistantView
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN, MODBUS_ENABLED, MODBUS_HOST, MODBUS_PORT
from .coordinator import CurveCoordinator

PLATFORMS = ["sensor", "binary_sensor", "climate", "number"]
CARD_URL = "/heat_pump_curve_optimizer/varmekurva-card.js"
CONTROLS_CARD_URL = "/heat_pump_curve_optimizer/varmekurva-controls-card.js"
ALARM_CARD_URL = "/heat_pump_curve_optimizer/alarm-card.js"
RUNTIME_CARD_URL = "/heat_pump_curve_optimizer/runtime-card.js"
HEAT_PUMP_CARD_URL = "/heat_pump_curve_optimizer/heat-pump-card.js"
HEAT_PUMP_IMAGE_URL = "/heat_pump_curve_optimizer/heat-pump-diagram.jpg"
LEGACY_CARD_URL = "/local/varmekurva-card.js"
_LOGGER = logging.getLogger(__name__)


class VarmekurvaCardView(HomeAssistantView):
    """Serve the card bundled with the integration."""

    url = CARD_URL
    name = "heat_pump_curve_optimizer:varmekurva_card"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        """Serve the current card and require browsers to revalidate it."""
        return web.FileResponse(
            Path(__file__).parent / "varmekurva-card.js",
            headers={"Cache-Control": "no-cache"},
        )


class VarmekurvaControlsCardView(HomeAssistantView):
    """Serve the separate manual controls card bundled with the integration."""

    url = CONTROLS_CARD_URL
    name = "heat_pump_curve_optimizer:varmekurva_controls_card"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        """Serve the current controls card and require browsers to revalidate it."""
        return web.FileResponse(
            Path(__file__).parent / "varmekurva-controls-card.js",
            headers={"Cache-Control": "no-cache"},
        )

class AlarmCardView(HomeAssistantView):
    """Serve the bundled read-only alarm card."""

    url = ALARM_CARD_URL
    name = "heat_pump_curve_optimizer:alarm_card"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        return web.FileResponse(
            Path(__file__).parent / "alarm-card.js",
            headers={"Cache-Control": "no-cache"},
        )


class RuntimeCardView(HomeAssistantView):
    """Serve the bundled runtime card."""

    url = RUNTIME_CARD_URL
    name = "heat_pump_curve_optimizer:runtime_card"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        return web.FileResponse(
            Path(__file__).parent / "runtime-card.js",
            headers={"Cache-Control": "no-cache"},
        )


class HeatPumpCardView(HomeAssistantView):
    """Serve the bundled heat pump diagram card."""

    url = HEAT_PUMP_CARD_URL
    name = "heat_pump_curve_optimizer:heat_pump_card"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        """Serve the current card and require browsers to revalidate it."""
        return web.FileResponse(
            Path(__file__).parent / "heat-pump-card.js",
            headers={"Cache-Control": "no-cache"},
        )


class HeatPumpImageView(HomeAssistantView):
    """Serve the diagram used by the bundled heat pump card."""

    url = HEAT_PUMP_IMAGE_URL
    name = "heat_pump_curve_optimizer:heat_pump_image"
    requires_auth = False

    async def get(self, request: web.Request) -> web.FileResponse:
        """Serve the bundled diagram and require browsers to revalidate it."""
        return web.FileResponse(
            Path(__file__).parent / "heat-pump-diagram.jpg",
            headers={"Cache-Control": "no-cache"},
        )


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled dashboard cards once per Home Assistant process."""
    hass.data.setdefault(DOMAIN, {})["_yaml_modbus_endpoints"] = {
        (hub.get("host", "").lower(), hub.get("port", 502))
        for hub in config.get("modbus", [])
        if hub.get("type") == "tcp"
    }
    hass.http.register_view(VarmekurvaCardView())
    hass.http.register_view(VarmekurvaControlsCardView())
    hass.http.register_view(AlarmCardView())
    hass.http.register_view(RuntimeCardView())
    hass.http.register_view(HeatPumpCardView())
    hass.http.register_view(HeatPumpImageView())
    lovelace = hass.data[LOVELACE_DATA]
    resources = lovelace.resources
    if lovelace.resource_mode != MODE_STORAGE or not isinstance(
        resources, ResourceStorageCollection
    ):
        _LOGGER.warning(
            "Register the card resources %s, %s, %s, %s and %s in Lovelace YAML",
            CARD_URL, CONTROLS_CARD_URL, ALARM_CARD_URL, RUNTIME_CARD_URL,
            HEAT_PUMP_CARD_URL,
        )
        return True

    await resources.async_get_info()

    def matches(item: dict, path: str) -> bool:
        url = urlsplit(item["url"])
        return not url.scheme and not url.netloc and url.path == path

    for path, legacy_path in (
        (CARD_URL, LEGACY_CARD_URL),
        (CONTROLS_CARD_URL, None),
        (ALARM_CARD_URL, None),
        (RUNTIME_CARD_URL, None),
        (HEAT_PUMP_CARD_URL, None),
    ):
        items = resources.async_items()
        current = [item for item in items if matches(item, path)]
        old = (
            [item for item in items if matches(item, legacy_path)]
            if legacy_path else []
        )
        if len(old) > 1 or len(current) > 1 or (old and current):
            _LOGGER.warning("Multiple heat pump card resources found; update them manually")
        elif old:
            await resources.async_update_item(
                old[0]["id"], {"url": path, "res_type": "module"}
            )
        elif not current:
            await resources.async_create_item({"url": path, "res_type": "module"})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the recommendation coordinator and sensors."""
    coordinator = CurveCoordinator(hass, entry)
    settings = {**entry.data, **entry.options}
    if settings.get(MODBUS_ENABLED, False):
        from .modbus_coordinator import ModbusCoordinator

        endpoint = (settings[MODBUS_HOST].lower(), int(settings[MODBUS_PORT]))
        if endpoint in hass.data[DOMAIN].get("_yaml_modbus_endpoints", set()):
            raise ConfigEntryError("Remove the heat pump Modbus YAML hub and restart before enabling direct Modbus")
        for other in hass.config_entries.async_entries(DOMAIN):
            if other.entry_id == entry.entry_id:
                continue
            other_settings = {**other.data, **other.options}
            if other_settings.get(MODBUS_ENABLED) and endpoint == (
                other_settings.get(MODBUS_HOST, "").lower(), other_settings.get(MODBUS_PORT)
            ):
                raise ConfigEntryError("This Modbus endpoint is already configured")
        coordinator.modbus = ModbusCoordinator(hass, entry)
        entry.async_on_unload(coordinator.modbus.close)
        from .alarm_history_manager import AlarmHistoryManager

        modbus = coordinator.modbus
        coordinator.alarm_history = AlarmHistoryManager(hass, entry, modbus)
        entry.async_on_unload(coordinator.alarm_history.close)

        def stop_modbus(event) -> None:
            if coordinator.modbus_startup_task is not None:
                coordinator.modbus_startup_task.cancel()
            modbus.close()

        entry.async_on_unload(hass.bus.async_listen_once(
            EVENT_HOMEASSISTANT_STOP, stop_modbus
        ))
    entry.async_on_unload(await coordinator.async_initialize())
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    if coordinator.modbus is not None and coordinator.alarm_history is not None:
        modbus = coordinator.modbus
        alarm_history = coordinator.alarm_history

        async def initialize_modbus() -> None:
            await modbus.async_refresh()
            await coordinator.async_request_refresh()
            await alarm_history.async_initialize()
            modbus.async_update_listeners()

        coordinator.modbus_startup_task = entry.async_create_background_task(
            hass, initialize_modbus(), "Scandinavia 9000 initial Modbus refresh"
        )
    return True


async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when the selected inputs change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the sensors and coordinator."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    coordinator = hass.data[DOMAIN][entry.entry_id]
    if coordinator.modbus_startup_task is not None and not coordinator.modbus_startup_task.done():
        coordinator.modbus_startup_task.cancel()
        with suppress(asyncio.CancelledError):
            await coordinator.modbus_startup_task
    if coordinator.alarm_history is not None:
        if coordinator.alarm_history.ready:
            await coordinator.alarm_history.async_shutdown()
        else:
            coordinator.alarm_history.close()
    hass.data[DOMAIN].pop(entry.entry_id)
    return True

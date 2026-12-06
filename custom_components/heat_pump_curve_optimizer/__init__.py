"""Read-only recommendations for heat pump curves."""

from __future__ import annotations

import logging
from pathlib import Path
from urllib.parse import urlsplit

from aiohttp import web
from homeassistant.components.lovelace import LOVELACE_DATA, MODE_STORAGE
from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.http import HomeAssistantView
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .coordinator import CurveCoordinator

PLATFORMS = ["sensor"]
CARD_URL = "/heat_pump_curve_optimizer/varmekurva-card.js"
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


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the bundled card once per Home Assistant process."""
    hass.http.register_view(VarmekurvaCardView())
    lovelace = hass.data[LOVELACE_DATA]
    resources = lovelace.resources
    if lovelace.resource_mode != MODE_STORAGE or not isinstance(
        resources, ResourceStorageCollection
    ):
        _LOGGER.warning("Register the card resource %s in Lovelace YAML", CARD_URL)
        return True

    await resources.async_get_info()
    items = resources.async_items()

    def matches(item: dict, path: str) -> bool:
        url = urlsplit(item["url"])
        return not url.scheme and not url.netloc and url.path == path

    old = [item for item in items if matches(item, LEGACY_CARD_URL)]
    current = [item for item in items if matches(item, CARD_URL)]
    if len(old) > 1 or len(current) > 1 or (old and current):
        _LOGGER.warning("Multiple heat pump card resources found; update them manually")
    elif old:
        await resources.async_update_item(
            old[0]["id"], {"url": CARD_URL, "res_type": "module"}
        )
    elif not current:
        await resources.async_create_item({"url": CARD_URL, "res_type": "module"})
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up the recommendation coordinator and sensors."""
    coordinator = CurveCoordinator(hass, entry)
    entry.async_on_unload(await coordinator.async_initialize())
    await coordinator.async_config_entry_first_refresh()
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_update_listener))
    return True


async def async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload when the selected inputs change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload the sensors and coordinator."""
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    hass.data[DOMAIN].pop(entry.entry_id)
    return True

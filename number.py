"""Number platform for Heat Pump Curve Optimizer - Adjustment parameters"""
from __future__ import annotations

import logging
from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up number entities for curve adjustment."""
    
    data = hass.data[DOMAIN][entry.entry_id]
    
    async_add_entities([
        CurveAdjustmentNumber(hass, entry, "comfort_factor", "Comfort Factor", -5, 5, 0),
        CurveAdjustmentNumber(hass, entry, "efficiency_factor", "Efficiency Factor", -5, 5, 0),
        CurveAdjustmentNumber(hass, entry, "cop_target", "Target COP", 2, 6, 4),
    ])


class CurveAdjustmentNumber(NumberEntity):
    """Number entity for adjusting curve parameters"""
    
    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        param_key: str,
        name: str,
        min_val: float,
        max_val: float,
        default: float
    ):
        """Initialize the number entity."""
        
        self._hass = hass
        self._entry = entry
        self._param_key = param_key
        self._value = default
        
        self._attr_name = f"{entry.data.get('name', 'Heat Pump Curve')} {name}"
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_{param_key}"
        self._attr_min_value = min_val
        self._attr_max_value = max_val
        self._attr_step = 0.1
        self._attr_mode = NumberMode.SLIDER
        self._attr_native_value = default
        self._attr_native_unit_of_measurement = None
    
    async def async_set_native_value(self, value: float) -> None:
        """Set the number value."""
        self._attr_native_value = value
        self._value = value
        self.async_write_ha_state()
        
        # Trigger climate entity update
        _LOGGER.debug(f"Curve parameter {self._param_key} set to {value}")

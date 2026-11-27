"""Sensor platform for Heat Pump Curve Optimizer - Monitoring"""
from __future__ import annotations

import logging
from homeassistant.components.sensor import SensorEntity, SensorStateClass, SensorDeviceClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up sensor entities for monitoring."""
    
    async_add_entities([
        RecommendedSupplyTempSensor(hass, entry),
        HeatingDemandSensor(hass, entry),
        CurveOffsetSensor(hass, entry),
    ])


class RecommendedSupplyTempSensor(SensorEntity):
    """Sensor showing recommended supply temperature"""
    
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        """Initialize the sensor."""
        
        self._hass = hass
        self._entry = entry
        
        self._attr_name = f"{entry.data.get('name', 'Heat Pump Curve')} Recommended Supply Temp"
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_recommended_supply"
        self._attr_device_class = SensorDeviceClass.TEMPERATURE
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = "°C"
    
    @property
    def native_value(self) -> float | None:
        """Return recommended supply temperature from climate entity"""
        
        # Get value from climate entity attributes
        climate = self._hass.data[DOMAIN].get(self._entry.entry_id, {})
        if isinstance(climate, dict) and "recommended_supply_temp" in climate:
            return climate["recommended_supply_temp"]
        
        return None


class HeatingDemandSensor(SensorEntity):
    """Sensor showing current heating demand"""
    
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        """Initialize the sensor."""
        
        self._hass = hass
        self._entry = entry
        
        self._attr_name = f"{entry.data.get('name', 'Heat Pump Curve')} Heating Demand"
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_heating_demand"
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = "%"
    
    @property
    def native_value(self) -> float | None:
        """Return heating demand percentage"""
        return None


class CurveOffsetSensor(SensorEntity):
    """Sensor showing current curve offset"""
    
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry):
        """Initialize the sensor."""
        
        self._hass = hass
        self._entry = entry
        
        self._attr_name = f"{entry.data.get('name', 'Heat Pump Curve')} Curve Offset"
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_curve_offset"
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_native_unit_of_measurement = "°C"
    
    @property
    def native_value(self) -> float | None:
        """Return current curve offset"""
        return None

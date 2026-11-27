"""Climate entity for Heat Pump Curve Optimizer"""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any, Optional

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.typing import StateType
from homeassistant.util.dt import utcnow

from .const import DOMAIN
from .curve_optimizer import HeatPumpCurveOptimizer

_LOGGER = logging.getLogger(__name__)

SCAN_INTERVAL = timedelta(seconds=5)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Set up the climate platform."""
    
    data = hass.data[DOMAIN][entry.entry_id]
    
    async_add_entities([
        HeatPumpCurveClimate(hass, entry, data)
    ])


class HeatPumpCurveClimate(ClimateEntity):
    """Heat pump curve optimizer climate entity"""
    
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, config: dict):
        """Initialize the climate entity."""
        
        self._hass = hass
        self._entry = entry
        self._config = config
        self._optimizer = HeatPumpCurveOptimizer()
        
        self._attr_name = config.get("name", "Heat Pump Curve")
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}"
        
        # Source entities to read from
        self._heat_pump_entity = config.get("heat_pump_entity")
        self._outdoor_temp_entity = config.get("outdoor_temp_entity")
        self._room_temp_entities = config.get("room_temp_entities", [])
        
        # Convert to list if it's a string
        if isinstance(self._room_temp_entities, str):
            self._room_temp_entities = [
                e.strip() for e in self._room_temp_entities.split(",") if e.strip()
            ]
        
        # Entities to control (output)
        self._control_entities = config.get("control_entities", [])
        self._enable_auto_control = config.get("enable_auto_control", False)
        
        # Room names for display
        room_names = config.get("room_names", "")
        self._room_names = [n.strip() for n in room_names.split(",")] if room_names else []
        
        # Settings
        self._target_temp = config.get("target_temp", 21)
        self._min_supply_temp = config.get("min_supply_temp", 30)
        self._max_supply_temp = config.get("max_supply_temp", 70)
        self._optimization_mode = config.get("optimization_mode", "balanced")
        self._update_interval = config.get("update_interval", 300)
        
        # State tracking
        self._current_supply_temp: Optional[float] = None
        self._current_outdoor_temp: Optional[float] = None
        self._current_room_temps: list = []
        self._current_cop: Optional[float] = None
        
        self._attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
        self._attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
        self._attr_hvac_mode = HVACMode.HEAT
        self._attr_min_temp = 15
        self._attr_max_temp = 30
        self._attr_target_temperature = self._target_temp
        self._attr_temperature_unit = "°C"
    
    async def async_added_to_hass(self) -> None:
        """Subscribe to state changes."""
        
        # Listen for state changes on all source entities
        entities_to_track = [
            self._heat_pump_entity,
            self._outdoor_temp_entity,
            *self._room_temp_entities
        ]
        
        for entity_id in entities_to_track:
            if entity_id:
                self.async_on_remove(
                    self._hass.bus.async_listen(
                        "state_changed",
                        self._on_state_changed(entity_id)
                    )
                )
        
        await self.async_update()
    
    def _on_state_changed(self, entity_id: str):
        """Create a state change listener callback."""
        
        async def handle_state_changed(event) -> None:
            if event.data.get("entity_id") == entity_id:
                await self.async_update()
                self.async_write_ha_state()
        
        return handle_state_changed
    
    async def async_update(self) -> None:
        """Update the climate entity and push to control entities."""
        
        # Get outdoor temperature
        outdoor_state = self._hass.states.get(self._outdoor_temp_entity)
        if outdoor_state:
            try:
                self._current_outdoor_temp = float(outdoor_state.state)
            except (ValueError, TypeError):
                _LOGGER.warning(f"Invalid outdoor temp from {self._outdoor_temp_entity}")
        
        # Get room temperatures
        self._current_room_temps = []
        for entity_id in self._room_temp_entities:
            state = self._hass.states.get(entity_id)
            if state:
                try:
                    self._current_room_temps.append(float(state.state))
                except (ValueError, TypeError):
                    _LOGGER.warning(f"Invalid room temp from {entity_id}")
        
        # Get heat pump current state
        hp_state = self._hass.states.get(self._heat_pump_entity)
        if hp_state:
            # Try to extract COP from attributes
            if "current_cop" in hp_state.attributes:
                try:
                    self._current_cop = float(hp_state.attributes["current_cop"])
                except (ValueError, TypeError):
                    pass
        
        # Calculate optimal curve
        if self._current_outdoor_temp is not None:
            # Determine heating demand (simplified)
            avg_room = sum(self._current_room_temps) / len(self._current_room_temps) if self._current_room_temps else self._target_temp
            heating_demand = max(0, (self._target_temp - avg_room) / 10 + 0.5)
            heating_demand = max(0, min(1, heating_demand))
            
            curve_point = self._optimizer.calculate_optimal_curve(
                outdoor_temp=self._current_outdoor_temp,
                room_temps=self._current_room_temps or [self._target_temp],
                target_room_temp=self._target_temp,
                current_cop=self._current_cop,
                heating_demand=heating_demand
            )
            
            self._current_supply_temp = curve_point.supply_temp
            
            # Update entity extra state
            room_temp_display = {}
            for i, temp in enumerate(self._current_room_temps):
                room_name = self._room_names[i] if i < len(self._room_names) else f"Room {i+1}"
                room_temp_display[room_name] = round(temp, 1)
            
            self._attr_extra_state_attributes = {
                "outdoor_temperature": round(self._current_outdoor_temp, 1),
                "room_temperatures": room_temp_display,
                "recommended_supply_temp": round(self._current_supply_temp, 1),
                "current_cop": round(self._current_cop, 2) if self._current_cop else None,
                "optimization_mode": self._optimization_mode,
                "control_entities": self._control_entities,
                "auto_control_enabled": self._enable_auto_control,
            }
            
            # Push to control entities if auto control is enabled
            if self._enable_auto_control:
                await self._push_to_control_entities(self._current_supply_temp)
    
    async def _push_to_control_entities(self, supply_temp: float) -> None:
        """Push calculated supply temperature to control entities."""
        
        for entity_id in self._control_entities:
            if not entity_id:
                continue
            
            entity_state = self._hass.states.get(entity_id)
            if not entity_state:
                _LOGGER.warning(f"Control entity not found: {entity_id}")
                continue
            
            domain = entity_id.split(".")[0]
            
            try:
                if domain == "number":
                    # Set value for number entity
                    await self._hass.services.async_call(
                        "number",
                        "set_value",
                        {
                            "entity_id": entity_id,
                            "value": min(self._max_supply_temp, max(self._min_supply_temp, supply_temp))
                        }
                    )
                    _LOGGER.debug(f"Set {entity_id} to {supply_temp}°C")
                
                elif domain == "climate":
                    # For climate entity, we might adjust target temp
                    # This depends on the specific implementation
                    _LOGGER.debug(f"Climate control for {entity_id} - consider custom implementation")
            
            except Exception as e:
                _LOGGER.error(f"Error pushing to control entity {entity_id}: {e}")
    
    @property
    def current_temperature(self) -> Optional[float]:
        """Return current room temperature (average of sensors)"""
        if self._current_room_temps:
            return sum(self._current_room_temps) / len(self._current_room_temps)
        return None
    
    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if "temperature" in kwargs:
            self._target_temp = kwargs["temperature"]
            self._attr_target_temperature = self._target_temp
            await self.async_update()
            self.async_write_ha_state()

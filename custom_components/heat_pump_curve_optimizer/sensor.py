"""Read-only recommendation and diagnostic sensors."""

from __future__ import annotations

from typing import Any, TYPE_CHECKING

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, TARGET_HEATING_FRACTION
from .alarm_registers import ALARMS
from .coordinator import CurveCoordinator
from .modbus_coordinator import ModbusCoordinator
from .modbus_entity import ModbusEntity
from .modbus_registers import Register, SENSORS

if TYPE_CHECKING:
    from .alarm_history_manager import AlarmHistoryManager


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Create recommendation and status sensors."""
    coordinator: CurveCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [CurveRecommendation(coordinator, entry), CurveStatus(coordinator, entry)]
    if coordinator.modbus is not None:
        entities.extend(ModbusSensor(coordinator.modbus, register) for register in SENSORS)
        if coordinator.alarm_history is not None:
            entities.append(AlarmHistorySensor(coordinator.modbus, coordinator.alarm_history, entry))
    async_add_entities(entities)


class ModbusSensor(ModbusEntity, SensorEntity):
    def __init__(self, coordinator: ModbusCoordinator, register: Register) -> None:
        super().__init__(coordinator, register)
        self._attr_native_unit_of_measurement = register.unit
        self._attr_state_class = SensorStateClass(register.state_class)

    @property
    def native_value(self) -> float | int | None:
        return (self.coordinator.data or {}).get(self.register.name)


class AlarmHistorySensor(CoordinatorEntity[ModbusCoordinator], SensorEntity):
    """Expose the persisted alarm history to the bundled card."""

    _attr_name = "Scandinavia 9000 larmhistorik"
    _attr_icon = "mdi:history"

    def __init__(
        self, coordinator: ModbusCoordinator, manager: AlarmHistoryManager, entry: ConfigEntry
    ) -> None:
        super().__init__(coordinator)
        self.manager = manager
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_alarm_history"

    @property
    def available(self) -> bool:
        return super().available and self.manager.ready

    @property
    def native_value(self) -> int:
        return len(self.manager.history.recent)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        definitions = {alarm.address + 1: alarm for alarm in ALARMS}
        return {
            "scandinavia_alarm_history": True,
            "active": {
                str(address): timestamp
                for address, timestamp in self.manager.history.active.items()
            },
            "recent": [
                {
                    **event,
                    "name": definitions[event["address"]].label,
                    "category": definitions[event["address"]].category,
                }
                for event in self.manager.history.recent
                if event["address"] in definitions
            ],
        }


class CurveRecommendation(CoordinatorEntity[CurveCoordinator], SensorEntity):
    """A suggested slope which is never written to the pump."""

    _attr_has_entity_name = True
    _attr_translation_key = "recommended_slope"

    def __init__(self, coordinator: CurveCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_recommended_slope"

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.data.recommendation is not None

    @property
    def native_value(self) -> float | None:
        recommendation = self.coordinator.data.recommendation
        return recommendation.slope if recommendation else None


class CurveStatus(CoordinatorEntity[CurveCoordinator], SensorEntity):
    """Describe the advice and which inputs were used."""

    _attr_has_entity_name = True
    _attr_translation_key = "recommendation_status"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = ["raise", "lower", "hold", "insufficient_data"]

    def __init__(self, coordinator: CurveCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_recommendation_status"

    @property
    def native_value(self) -> str:
        recommendation = self.coordinator.data.recommendation
        return recommendation.direction if recommendation else "insufficient_data"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        data = self.coordinator.data
        recommendation = data.recommendation
        return {
            "mode": recommendation.mode if recommendation else None,
            "issues": data.issues,
            "outdoor_temperature": data.outdoor,
            "supply_temperature": data.supply,
            "current_slope": data.slope,
            "rooms": {
                room.entity_id: {
                    "temperature": room.current,
                    "target": room.target,
                    "heating_hours": room.heating_seconds / 3600,
                    "heating_fraction": room.heating_fraction,
                }
                for room in data.rooms
            },
            "room_level_at_zero_outdoor": data.room_level,
            "calculation_interval_hours": data.calculation_interval_hours,
            "heating_history_window_hours": data.calculation_interval_hours,
            "heating_history_coverage_hours": data.heating_history_coverage_hours,
            "target_heating_fraction": TARGET_HEATING_FRACTION,
            "room_temperature_guardrail": data.room_temperature_guardrail,
            "priority_room": recommendation.priority_room if recommendation else None,
            "priority_heating_fraction": (
                recommendation.priority_heating_fraction if recommendation else None
            ),
            "thermostat_actions": {
                room.entity_id: room.hvac_action for room in data.rooms
            },
        }

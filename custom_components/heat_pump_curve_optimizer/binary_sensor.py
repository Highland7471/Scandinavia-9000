"""Existing heat pump operating and summary-alarm flags."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .alarm_registers import ALARMS, Alarm
from .modbus_coordinator import ModbusCoordinator
from .modbus_entity import ModbusEntity
from .modbus_registers import BINARY_SENSORS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id].modbus
    if coordinator is not None:
        async_add_entities(ModbusBinarySensor(coordinator, register) for register in BINARY_SENSORS)
        async_add_entities(ModbusAlarm(coordinator, alarm) for alarm in ALARMS)


class ModbusBinarySensor(ModbusEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        value = (self.coordinator.data or {}).get(self.register.name)
        return bool(value) if value is not None else None


class ModbusAlarm(ModbusBinarySensor):
    """A read-only discrete alarm with its documented category."""

    def __init__(self, coordinator: ModbusCoordinator, register: Alarm) -> None:
        super().__init__(coordinator, register)
        self._attr_name = register.label
        self._attr_extra_state_attributes = {
            "scandinavia_alarm": True,
            "alarm_category": register.category,
            "alarm_address": register.address + 1,
        }

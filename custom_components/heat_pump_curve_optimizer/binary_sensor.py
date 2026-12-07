"""Existing heat pump operating and summary-alarm flags."""

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .modbus_entity import ModbusEntity
from .modbus_registers import BINARY_SENSORS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id].modbus
    if coordinator is not None:
        async_add_entities(ModbusBinarySensor(coordinator, register) for register in BINARY_SENSORS)


class ModbusBinarySensor(ModbusEntity, BinarySensorEntity):
    @property
    def is_on(self) -> bool | None:
        value = self.coordinator.data.get(self.register.name)
        return bool(value) if value is not None else None

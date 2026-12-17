"""Manually adjustable heat-pump curve settings."""

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .modbus_coordinator import ModbusCoordinator
from .modbus_entity import ModbusEntity
from .modbus_registers import CURVE_CONTROL_LIMITS, SENSORS, Register


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Create controls only when direct Modbus is configured."""
    coordinator = hass.data[DOMAIN][entry.entry_id].modbus
    if coordinator is None:
        return
    registers = {register.name: register for register in SENSORS}
    async_add_entities(
        CurveSetting(coordinator, registers[name], *limits)
        for name, limits in CURVE_CONTROL_LIMITS.items()
    )


class CurveSetting(ModbusEntity, NumberEntity):
    """A guarded, explicitly manual single-register control."""

    _attr_mode = NumberMode.BOX
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ModbusCoordinator,
        register: Register,
        min_value: float,
        max_value: float,
        step: float,
    ) -> None:
        super().__init__(coordinator, register)
        self._attr_unique_id += "_number"
        self.entity_id = f"number.{register.entity_id.split('.', 1)[1]}"
        self._attr_native_min_value = min_value
        self._attr_native_max_value = max_value
        self._attr_native_step = step
        self._attr_native_unit_of_measurement = register.unit
        self._attr_name = register.name

    @property
    def native_value(self) -> float | int | None:
        """Return the most recently confirmed holding-register value."""
        value = (self.coordinator.data or {}).get(self.register.name)
        return value if isinstance(value, (float, int)) and not isinstance(value, bool) else None

    async def async_set_native_value(self, value: float) -> None:
        """Write manually and only publish a value after the pump confirms it."""
        await self.coordinator.async_set_curve_setting(self.register.name, value)

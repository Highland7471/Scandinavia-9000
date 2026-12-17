"""Manual radiator-stop setpoint, without automatic pump control."""

from typing import Any

from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .modbus_coordinator import ModbusCoordinator
from .modbus_entity import ModbusEntity
from .modbus_registers import SENSORS


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id].modbus
    if coordinator is not None:
        async_add_entities([RadiatorStop(coordinator)])


class RadiatorStop(ModbusEntity, ClimateEntity):
    _attr_supported_features = ClimateEntityFeature.TARGET_TEMPERATURE
    _attr_hvac_modes = [HVACMode.AUTO]
    _attr_hvac_mode = HVACMode.AUTO
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_precision = 0.1
    _attr_min_temp = 10
    _attr_max_temp = 25
    _attr_target_temperature_step = 1
    _enable_turn_on_off_backwards_compatibility = False

    def __init__(self, coordinator: ModbusCoordinator) -> None:
        super().__init__(coordinator, SENSORS[0])
        self._attr_name = "VP_radiator_stopp-clim"
        self._attr_unique_id = f"{DOMAIN}_{coordinator.identity}_holding_603_climate"
        self.entity_id = "climate.vp_radiator_stopp_clim"

    @property
    def native_current_temperature(self) -> float | None:
        return (self.coordinator.data or {}).get(self.register.name)

    @property
    def native_target_temperature(self) -> float | None:
        return self.native_current_temperature

    async def async_set_temperature(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_radiator_stop(kwargs[ATTR_TEMPERATURE])

"""Common identity and availability for the migrated heat pump entities."""

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .alarm_registers import Alarm
from .modbus_coordinator import ModbusCoordinator
from .modbus_registers import Register


class ModbusEntity(CoordinatorEntity[ModbusCoordinator]):
    """Keep legacy entity IDs as suggestions and add stable unique IDs."""

    def __init__(self, coordinator: ModbusCoordinator, register: Register | Alarm) -> None:
        super().__init__(coordinator)
        self.register = register
        self._attr_name = register.name
        self._attr_unique_id = f"{DOMAIN}_{coordinator.identity}_{register.kind}_{register.address}"
        self.entity_id = register.entity_id
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.identity)},
            name="Scandinavia 9000",
            model="CCVPRO 2 System 1",
        )

    @property
    def available(self) -> bool:
        return (
            super().available
            and (self.coordinator.data or {}).get(self.register.name) is not None
        )

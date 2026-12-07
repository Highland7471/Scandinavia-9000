"""Serialized, asynchronous Modbus TCP communication with the heat pump."""

from __future__ import annotations

import asyncio
from datetime import timedelta
import logging
import math
from time import monotonic

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from pymodbus.client import AsyncModbusTcpClient
from pymodbus.exceptions import ModbusException

from .const import MODBUS_DEVICE, MODBUS_HOST, MODBUS_PORT
from .modbus_registers import REGISTERS

_LOGGER = logging.getLogger(__name__)


class ModbusCoordinator(DataUpdateCoordinator[dict[str, float | int | bool | None]]):
    """Poll only configured registers; never write recommendations."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        settings = {**entry.data, **entry.options}
        self.host = settings[MODBUS_HOST]
        self.port = int(settings[MODBUS_PORT])
        self.device_address = int(settings[MODBUS_DEVICE])
        self.identity = f"{self.host.lower()}:{self.port}:{self.device_address}"
        self.client = AsyncModbusTcpClient(self.host, port=self.port, timeout=10, retries=0)
        self._lock = asyncio.Lock()
        self._last_reads: dict[str, float] = {}
        super().__init__(
            hass, _LOGGER, name="Scandinavia 9000 Modbus",
            config_entry=entry, update_interval=timedelta(seconds=15),
        )

    def close(self) -> None:
        """Close the socket when the entry unloads or Home Assistant stops."""
        self.client.close()

    async def _connect(self) -> None:
        if not self.client.connected:
            if not await self.client.connect():
                raise UpdateFailed(f"Cannot connect to Modbus at {self.host}:{self.port}")
            self._last_reads.clear()
            await asyncio.sleep(5)

    async def _async_update_data(self) -> dict[str, float | int | bool | None]:
        async with self._lock:
            try:
                await self._connect()
                values = dict(self.data or {})
                for register in REGISTERS:
                    now = monotonic()
                    if now - self._last_reads.get(register.name, -math.inf) < register.interval:
                        continue
                    reader = {
                        "input": self.client.read_input_registers,
                        "holding": self.client.read_holding_registers,
                        "coil": self.client.read_coils,
                    }[register.kind]
                    result = await reader(
                        register.address, count=register.count,
                        device_id=self.device_address,
                    )
                    self._last_reads[register.name] = monotonic()
                    if result.isError():
                        _LOGGER.error("Modbus %s at address %s: %s",
                                      register.name, register.address, result)
                        values[register.name] = None
                    elif register.kind == "coil":
                        if not result.bits:
                            raise UpdateFailed(f"Empty coil response for {register.name}")
                        values[register.name] = bool(result.bits[0])
                    else:
                        values[register.name] = register.decode(result.registers)
                    await asyncio.sleep(0.005)
                if not any(value is not None for value in values.values()):
                    raise UpdateFailed("No heat pump registers could be read")
                return values
            except (ModbusException, OSError, TimeoutError, ValueError) as err:
                self.close()
                raise UpdateFailed(f"Modbus read failed: {err}") from err

    async def async_set_radiator_stop(self, temperature: float) -> None:
        """Write only the existing radiator-stop setpoint (FC16, address 603)."""
        if (
            isinstance(temperature, bool)
            or not isinstance(temperature, (int, float))
            or not math.isfinite(temperature)
            or not 10 <= temperature <= 25
        ):
            raise HomeAssistantError("Radiator stop must be between 10 and 25 °C")
        async with self._lock:
            try:
                await self._connect()
                raw = round(temperature * 10)
                result = await self.client.write_registers(
                    603, [raw], device_id=self.device_address,
                )
                if result.isError():
                    raise HomeAssistantError(f"Modbus radiator-stop write rejected: {result}")
                await asyncio.sleep(0.005)
                result = await self.client.read_holding_registers(
                    603, count=1, device_id=self.device_address,
                )
                if result.isError() or result.registers != [raw]:
                    raise HomeAssistantError("Modbus radiator-stop readback did not match")
                values = dict(self.data or {})
                values["VP_radiator_stopp"] = round(raw * 0.1, 1)
                self._last_reads["VP_radiator_stopp"] = monotonic()
                self.async_set_updated_data(values)
            except (ModbusException, OSError, TimeoutError, UpdateFailed) as err:
                self.close()
                error = HomeAssistantError(f"Modbus radiator-stop write failed: {err}")
                self.async_set_update_error(error)
                raise error from err
            except HomeAssistantError as err:
                self.async_set_update_error(err)
                raise

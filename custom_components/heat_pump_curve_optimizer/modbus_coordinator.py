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
from .alarm_registers import ALARMS
from .modbus_registers import CURVE_CONTROL_LIMITS, REGISTERS, SENSORS

_LOGGER = logging.getLogger(__name__)

MODBUS_INTER_MESSAGE_DELAY = 0.05

ALARM_READ_RANGES = ((100, 21), (159, 19), (200, 64), (264, 32))
ALARM_GROUPS = tuple(
    (start, count, tuple(alarm for alarm in ALARMS if start <= alarm.address < start + count))
    for start, count in ALARM_READ_RANGES
)


class ModbusCoordinator(DataUpdateCoordinator[dict[str, float | int | bool | None]]):
    """Poll registers and verify explicit writes to the approved settings."""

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
                    await asyncio.sleep(MODBUS_INTER_MESSAGE_DELAY)
                for start, count, group in ALARM_GROUPS:
                    key = f"alarm_group_{start}"
                    if monotonic() - self._last_reads.get(key, -math.inf) < 60:
                        continue
                    result = await self.client.read_discrete_inputs(
                        start, count=count, device_id=self.device_address,
                    )
                    self._last_reads[key] = monotonic()
                    if result.isError() or len(result.bits) < count:
                        _LOGGER.error("Modbus alarm read failed at address %s: %s", start, result)
                        for alarm in group:
                            values[alarm.name] = None
                    else:
                        for alarm in group:
                            values[alarm.name] = bool(result.bits[alarm.address - start])
                    await asyncio.sleep(MODBUS_INTER_MESSAGE_DELAY)
                if not any(value is not None for value in values.values()):
                    raise UpdateFailed("No heat pump registers could be read")
                return values
            except (ModbusException, OSError, TimeoutError, ValueError) as err:
                self.close()
                raise UpdateFailed(f"Modbus read failed: {err}") from err

    async def async_set_radiator_stop(self, temperature: float) -> None:
        """Write only the existing radiator-stop setpoint (FC16, address 603)."""
        register = next(item for item in SENSORS if item.name == "VP_radiator_stopp")
        await self._async_write_register(
            register.name, temperature, min_value=10, max_value=25, step=1,
        )

    async def async_set_curve_setting(self, name: str, value: float) -> None:
        """Write an explicitly selected curve setting within its configured guardrails."""
        limits = CURVE_CONTROL_LIMITS.get(name)
        if limits is None:
            raise HomeAssistantError(f"{name} is not an allowed curve setting")
        register = next(item for item in SENSORS if item.name == name)
        await self._async_write_register(
            name, value, min_value=limits[0], max_value=limits[1], step=limits[2],
        )

    async def _async_write_register(
        self,
        name: str,
        value: float,
        *,
        min_value: float,
        max_value: float,
        step: float,
    ) -> None:
        """Write one holding register and require a matching readback."""
        register = next(item for item in SENSORS if item.name == name)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not min_value <= value <= max_value
            or not math.isclose(
                (value - min_value) / step,
                round((value - min_value) / step),
                rel_tol=0,
                abs_tol=1e-8,
            )
        ):
            raise HomeAssistantError(
                f"{name} must be between {min_value:g} and {max_value:g} "
                f"in steps of {step:g}"
            )

        if register.kind != "holding":
            raise HomeAssistantError(f"{name} is not a writable holding register")

        async with self._lock:
            if self.data is None or self.data.get(name) is None:
                raise HomeAssistantError(
                    f"{name} has no confirmed current reading; write was not attempted"
                )
            try:
                await self._connect()
                raw = round(value / register.scale) & 0xFFFF
                result = await self.client.write_registers(
                    register.address, [raw], device_id=self.device_address,
                )
                if result.isError():
                    raise HomeAssistantError(
                        f"Heat pump rejected the {name} write: {result}"
                    )
                await asyncio.sleep(MODBUS_INTER_MESSAGE_DELAY)
                result = await self.client.read_holding_registers(
                    register.address, count=register.count,
                    device_id=self.device_address,
                )
                if result.isError():
                    values = dict(self.data)
                    values[name] = None
                    self._last_reads.pop(name, None)
                    self.async_set_updated_data(values)
                    raise HomeAssistantError(
                        f"{name} write was acknowledged, but the heat pump did not "
                        "confirm the new value. Check the current value before retrying."
                    )
                actual = register.decode(result.registers)
                values = dict(self.data or {})
                values[name] = actual
                self._last_reads[name] = monotonic()
                self.async_set_updated_data(values)
                if actual != round(value, register.precision):
                    raise HomeAssistantError(
                        f"The heat pump stored {actual} for {name}, "
                        f"not the requested value {value:g}"
                    )
            except (ModbusException, OSError, TimeoutError, UpdateFailed) as err:
                self.close()
                values = dict(self.data or {})
                values[name] = None
                self._last_reads.pop(name, None)
                self.async_set_updated_data(values)
                raise HomeAssistantError(
                    f"The {name} write could not be confirmed; it may have reached "
                    "the heat pump. Check its current value before retrying."
                ) from err

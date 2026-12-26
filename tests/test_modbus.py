"""Test migrated register decoding and real Modbus TCP requests on loopback."""

import asyncio
from enum import IntFlag, StrEnum
import importlib
from pathlib import Path
import re
import struct
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
PACKAGE = "_modbus_test"


class UpdateFailed(Exception):
    pass


class HomeAssistantError(Exception):
    pass


class Coordinator:
    def __class_getitem__(cls, item):
        return cls

    def __init__(self, *args, **kwargs):
        self.data = None
        self.last_update_success = True

    def async_set_updated_data(self, data):
        self.data = data
        self.last_update_success = True

    def async_set_update_error(self, error):
        self.last_update_success = False


def load_modbus():
    package = ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]
    entries = ModuleType("homeassistant.config_entries")
    entries.ConfigEntry = object
    core = ModuleType("homeassistant.core")
    core.HomeAssistant = object
    errors = ModuleType("homeassistant.exceptions")
    errors.HomeAssistantError = HomeAssistantError
    helpers = ModuleType("homeassistant.helpers.update_coordinator")
    helpers.DataUpdateCoordinator = Coordinator
    helpers.UpdateFailed = UpdateFailed
    modules = {
        PACKAGE: package,
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.config_entries": entries,
        "homeassistant.core": core,
        "homeassistant.exceptions": errors,
        "homeassistant.helpers": ModuleType("homeassistant.helpers"),
        "homeassistant.helpers.update_coordinator": helpers,
    }
    with patch.dict(sys.modules, modules):
        registers = importlib.import_module(f"{PACKAGE}.modbus_registers")
        transport = importlib.import_module(f"{PACKAGE}.modbus_coordinator")
    return registers, transport


def load_platforms(registers, transport):
    class Entity:
        pass

    class CoordinatorEntity(Entity):
        def __class_getitem__(cls, item):
            return cls

        def __init__(self, coordinator):
            self.coordinator = coordinator

        @property
        def available(self):
            return self.coordinator.last_update_success

    class StateClass(StrEnum):
        MEASUREMENT = "measurement"
        TOTAL_INCREASING = "total_increasing"

    class Features(IntFlag):
        TARGET_TEMPERATURE = 1

    class NumberMode(StrEnum):
        BOX = "box"

    update = ModuleType("homeassistant.helpers.update_coordinator")
    update.CoordinatorEntity = CoordinatorEntity
    entity = ModuleType("homeassistant.helpers.entity")
    entity.DeviceInfo = dict
    platform = ModuleType("homeassistant.helpers.entity_platform")
    platform.AddEntitiesCallback = object
    sensor = ModuleType("homeassistant.components.sensor")
    sensor.SensorEntity = type("SensorEntity", (Entity,), {})
    sensor.SensorStateClass = StateClass
    sensor.SensorDeviceClass = SimpleNamespace(ENUM="enum")
    binary = ModuleType("homeassistant.components.binary_sensor")
    binary.BinarySensorEntity = type("BinarySensorEntity", (Entity,), {})
    climate = ModuleType("homeassistant.components.climate")
    climate.ClimateEntity = type("ClimateEntity", (Entity,), {})
    climate.ClimateEntityFeature = Features
    climate.HVACMode = SimpleNamespace(AUTO="auto")
    number = ModuleType("homeassistant.components.number")
    number.NumberEntity = type("NumberEntity", (Entity,), {})
    number.NumberMode = NumberMode
    const = ModuleType("homeassistant.const")
    const.ATTR_TEMPERATURE = "temperature"
    const.UnitOfTemperature = SimpleNamespace(CELSIUS="°C")
    entries = ModuleType("homeassistant.config_entries")
    entries.ConfigEntry = object
    core = ModuleType("homeassistant.core")
    core.HomeAssistant = object
    curve = ModuleType(f"{PACKAGE}.coordinator")
    curve.CurveCoordinator = object
    package = ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]
    modules = {
        PACKAGE: package,
        f"{PACKAGE}.modbus_registers": registers,
        f"{PACKAGE}.modbus_coordinator": transport,
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.components": ModuleType("homeassistant.components"),
        "homeassistant.components.sensor": sensor,
        "homeassistant.components.binary_sensor": binary,
        "homeassistant.components.climate": climate,
        "homeassistant.components.number": number,
        "homeassistant.const": const,
        "homeassistant.config_entries": entries,
        "homeassistant.core": core,
        "homeassistant.helpers": ModuleType("homeassistant.helpers"),
        "homeassistant.helpers.update_coordinator": update,
        "homeassistant.helpers.entity": entity,
        "homeassistant.helpers.entity_platform": platform,
        f"{PACKAGE}.coordinator": curve,
    }
    with patch.dict(sys.modules, modules):
        return tuple(importlib.import_module(f"{PACKAGE}.{name}") for name in (
            "sensor", "binary_sensor", "climate", "number",
        ))


class ModbusTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.registers, self.transport = load_modbus()
        self.requests = []
        self.failed_address = None
        self.reject_write = False
        self.wrong_readback = False
        self.radiator_stop = 200
        self.curve_values = {805: 42, 801: 200}
        self.written_addresses = set()
        self.failed_readback_address = None
        self.active_alarms = {100, 161, 205, 295}
        self.writers = set()
        self.sleep = AsyncMock()
        self.server = await asyncio.start_server(self.serve, "127.0.0.1", 0)
        port = self.server.sockets[0].getsockname()[1]
        entry = SimpleNamespace(data={
            "modbus_host": "127.0.0.1", "modbus_port": port,
            "modbus_device_address": 127,
        }, options={})
        self.coordinator = self.transport.ModbusCoordinator(None, entry)
        self.asyncio_patch = patch.object(
            self.transport, "asyncio", SimpleNamespace(
                Lock=asyncio.Lock, sleep=self.sleep,
            ),
        )
        self.asyncio_patch.start()

    async def asyncTearDown(self):
        self.coordinator.close()
        for writer in list(self.writers):
            writer.close()
            await writer.wait_closed()
        self.server.close()
        await self.server.wait_closed()
        self.asyncio_patch.stop()

    async def serve(self, reader, writer):
        self.writers.add(writer)
        try:
            while True:
                header = await reader.readexactly(7)
                transaction, protocol, length, device = struct.unpack(">HHHB", header)
                pdu = await reader.readexactly(length - 1)
                function = pdu[0]
                address, count = struct.unpack(">HH", pdu[1:5])
                self.requests.append((function, address, count, device))
                if (
                    address == self.failed_address
                    or (address == self.failed_readback_address and address in self.written_addresses)
                    or (function == 16 and self.reject_write)
                ):
                    reply = bytes([function | 0x80, 2])
                elif function == 16:
                    raw = struct.unpack(">H", pdu[6:8])[0]
                    if address == 603:
                        self.radiator_stop = raw
                    else:
                        self.curve_values[address] = raw
                    self.written_addresses.add(address)
                    reply = pdu[:5]
                elif function == 1:
                    reply = bytes([1, 1, int(address == 31)])
                elif function == 2:
                    packed = bytearray((count + 7) // 8)
                    for offset in range(count):
                        if address + offset in self.active_alarms:
                            packed[offset // 8] |= 1 << (offset % 8)
                    reply = bytes([2, len(packed)]) + bytes(packed)
                else:
                    if address == 603:
                        words = [self.radiator_stop + int(self.wrong_readback)]
                    elif address in self.curve_values:
                        words = [self.curve_values[address]]
                    elif address == 9:
                        words = [65511]  # Signed -2.5 degrees.
                    elif count == 2:
                        words = [1, 2]
                    else:
                        words = [0]
                    reply = bytes([function, count * 2]) + struct.pack(f">{count}H", *words)
                writer.write(struct.pack(">HHHB", transaction, protocol, len(reply) + 1, device) + reply)
                await writer.drain()
        except asyncio.IncompleteReadError:
            pass
        finally:
            self.writers.discard(writer)
            writer.close()

    async def test_reads_signed_temperatures_zero_counters_and_coils(self):
        data = await self.coordinator._async_update_data()
        self.coordinator.data = data
        self.assertEqual(data["VP_BRINE_IN_TMP"], -2.5)
        self.assertEqual(data["VP_UTETEMPERATUR"], 0)
        self.assertEqual(data["VP_drifttid_ccv"], 65538)
        self.assertIs(data["VP_DRIFT_KP1"], True)
        self.assertIs(data["VP_CP"], False)
        self.assertIn((3, 603, 1, 127), self.requests)
        self.assertIn((4, 199, 2, 127), self.requests)
        self.assertIn((1, 31, 1, 127), self.requests)
        self.assertFalse(any(function == 16 for function, *_ in self.requests))

    async def test_poll_requests_use_inter_message_delay(self):
        await self.coordinator._async_update_data()
        delays = [awaited.args[0] for awaited in self.sleep.await_args_list]
        self.assertEqual(delays, [5, *([0.05] * len(self.requests))])

    async def test_individual_poll_intervals_and_no_extra_register_ranges(self):
        with patch.object(self.transport, "monotonic", return_value=100):
            self.coordinator.data = await self.coordinator._async_update_data()
        self.assertEqual(len(self.requests), len(self.registers.REGISTERS) + 4)
        self.requests.clear()
        with patch.object(self.transport, "monotonic", return_value=115):
            await self.coordinator._async_update_data()
        self.assertEqual(self.requests, [])
        with patch.object(self.transport, "monotonic", return_value=159):
            await self.coordinator._async_update_data()
        self.assertEqual(self.requests, [])
        with patch.object(self.transport, "monotonic", return_value=160):
            await self.coordinator._async_update_data()
        self.assertEqual(len(self.requests), len(self.registers.REGISTERS) + 4)
        self.assertIn((1, 41, 1, 127), self.requests)

    async def test_alarm_reads_use_documented_ranges_and_preserve_unknowns(self):
        data = await self.coordinator._async_update_data()
        self.assertEqual(
            [request[:3] for request in self.requests if request[0] == 2],
            [(2, 100, 21), (2, 159, 19), (2, 200, 64), (2, 264, 32)],
        )
        self.assertIs(data["VP_LARM_101"], True)
        self.assertIs(data["VP_LARM_102"], False)
        self.assertIs(data["VP_LARM_162"], True)
        self.assertIs(data["VP_LARM_206"], True)
        self.assertIs(data["VP_LARM_296"], True)
        self.assertNotIn("VP_LARM_105", data)
        self.assertNotIn("VP_LARM_201", data)
        self.coordinator.data = data
        self.coordinator._last_reads.clear()
        self.failed_address = 159
        with self.assertLogs(self.transport.__name__, level="ERROR"):
            data = await self.coordinator._async_update_data()
        self.assertIsNone(data["VP_LARM_162"])
        self.assertIs(data["VP_LARM_101"], True)
        self.assertIs(data["VP_LARM_296"], True)
        self.coordinator.data = data
        self.coordinator._last_reads.clear()
        self.failed_address = None
        recovered = await self.coordinator._async_update_data()
        self.assertIs(recovered["VP_LARM_162"], True)

    async def test_alarm_card_catalog_matches_available_alarm_entities(self):
        source = (ROOT / "alarm-card.js").read_text(encoding="utf-8")
        match = re.search(r"const excluded = new Set\(\[([^]]+)\]\)", source)
        self.assertIsNotNone(match)
        excluded = {int(address) for address in re.findall(r"\d+", match.group(1))}
        documented = {
            address + 1
            for start, count in self.transport.ALARM_READ_RANGES
            for address in range(start, start + count)
        }
        self.assertEqual(
            documented - excluded,
            {alarm.address + 1 for alarm in self.transport.ALARMS},
        )

    async def test_short_alarm_response_marks_entire_group_unknown(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.coordinator._last_reads.clear()
        read_discrete_inputs = self.coordinator.client.read_discrete_inputs

        async def short_response(address, **kwargs):
            if address == 159:
                return SimpleNamespace(isError=lambda: False, bits=[False] * 18)
            return await read_discrete_inputs(address, **kwargs)

        with patch.object(self.coordinator.client, "read_discrete_inputs", side_effect=short_response):
            with self.assertLogs(self.transport.__name__, level="ERROR"):
                data = await self.coordinator._async_update_data()
        for alarm in self.transport.ALARM_GROUPS[1][2]:
            self.assertIsNone(data[alarm.name])
        self.assertIs(data["VP_LARM_101"], True)
        self.assertIs(data["VP_LARM_296"], True)

    async def test_register_error_is_unavailable_not_zero_or_previous_value(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.coordinator._last_reads.clear()
        self.failed_address = 9
        with self.assertLogs(self.transport.__name__, level="ERROR"):
            data = await self.coordinator._async_update_data()
        self.assertIsNone(data["VP_BRINE_IN_TMP"])
        self.assertEqual(data["VP_radiator_stopp"], 20)

    async def test_manual_temperature_uses_fc16_and_readback(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.sleep.reset_mock()
        self.requests.clear()
        await self.coordinator.async_set_radiator_stop(21)
        self.assertEqual(self.requests, [(16, 603, 1, 127), (3, 603, 1, 127)])
        self.sleep.assert_awaited_once_with(0.05)
        self.assertEqual(self.radiator_stop, 210)
        self.assertEqual(self.coordinator.data["VP_radiator_stopp"], 21)
        self.requests.clear()
        await self.coordinator.async_set_radiator_stop(17)
        self.assertEqual(self.radiator_stop, 170)
        self.requests.clear()
        for value in (9, 26, float("nan"), float("inf"), True, None, "twenty"):
            with self.subTest(value=value), self.assertRaises(HomeAssistantError):
                await self.coordinator.async_set_radiator_stop(value)
        self.assertEqual(self.requests, [])

    async def test_write_rejection_and_mismatched_readback_are_reported(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.reject_write = True
        with self.assertRaisesRegex(HomeAssistantError, "rejected"):
            await self.coordinator.async_set_radiator_stop(21)
        self.reject_write = False
        self.wrong_readback = True
        with self.assertRaisesRegex(HomeAssistantError, "stored 22.1"):
            await self.coordinator.async_set_radiator_stop(22)
        self.assertEqual(self.coordinator.data["VP_radiator_stopp"], 22.1)
        self.assertTrue(self.coordinator.last_update_success)

    async def test_concurrent_writes_are_serialized_with_their_readbacks(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.requests.clear()
        await asyncio.gather(
            self.coordinator.async_set_radiator_stop(21),
            self.coordinator.async_set_radiator_stop(22),
        )
        self.assertEqual([request[0] for request in self.requests], [16, 3, 16, 3])
        self.assertEqual(self.coordinator.data["VP_radiator_stopp"], 22)

    async def test_curve_controls_write_only_approved_registers_and_verify(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.requests.clear()
        await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_LUTNING", 43)
        self.assertEqual(self.requests, [(16, 805, 1, 127), (3, 805, 1, 127)])
        self.assertEqual(self.coordinator.data["VP_VS1_KURVA_LUTNING"], 43)
        self.requests.clear()
        await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_RUM_NIVA", 20.1)
        self.assertEqual(self.requests, [(16, 801, 1, 127), (3, 801, 1, 127)])
        self.assertEqual(self.coordinator.data["VP_VS1_KURVA_RUM_NIVA"], 20.1)
        self.assertEqual(self.curve_values, {805: 43, 801: 201})

    async def test_curve_limits_current_reading_and_whitelist_block_writes(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.requests.clear()
        for name, value in (
            ("VP_VS1_KURVA_LUTNING", 29),
            ("VP_VS1_KURVA_LUTNING", 50.1),
            ("VP_VS1_KURVA_LUTNING", 30.5),
            ("VP_VS1_KURVA_RUM_NIVA", 14.9),
            ("VP_VS1_KURVA_RUM_NIVA", 25.1),
            ("VP_VS1_KURVA_RUM_NIVA", 20.05),
            ("VP_VS1_KURVA_M30", -5.1),
            ("VP_VS1_KURVA_P12", 5.1),
            ("VP_VS1_KURVA_PM0", 0.05),
            ("VP_VS1_UNKNOWN", 1),
            ("VP_VS1_KURVA_LUTNING", float("nan")),
        ):
            with self.subTest(name=name, value=value), self.assertRaises(HomeAssistantError):
                await self.coordinator.async_set_curve_setting(name, value)
        self.coordinator.data["VP_VS1_KURVA_LUTNING"] = None
        with self.assertRaisesRegex(HomeAssistantError, "no confirmed current reading"):
            await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_LUTNING", 43)
        self.assertEqual(self.requests, [])

    async def test_breakpoints_write_signed_values_and_verify_each_register(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        for name, address in (
            ("VP_VS1_KURVA_M30", 844),
            ("VP_VS1_KURVA_M20", 845),
            ("VP_VS1_KURVA_M10", 846),
            ("VP_VS1_KURVA_PM0", 847),
            ("VP_VS1_KURVA_P6", 848),
            ("VP_VS1_KURVA_P12", 849),
        ):
            for value, raw in ((-5.0, 65486), (-0.1, 65535), (0.0, 0), (5.0, 50)):
                with self.subTest(name=name, value=value):
                    self.requests.clear()
                    await self.coordinator.async_set_curve_setting(name, value)
                    self.assertEqual(self.requests, [(16, address, 1, 127), (3, address, 1, 127)])
                    self.assertEqual(self.curve_values[address], raw)
                    self.assertEqual(self.coordinator.data[name], value)

    async def test_breakpoint_requires_a_reading_and_reports_unconfirmed_write(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.coordinator.data["VP_VS1_KURVA_PM0"] = None
        self.requests.clear()
        with self.assertRaisesRegex(HomeAssistantError, "no confirmed current reading"):
            await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_PM0", -1)
        self.assertEqual(self.requests, [])
        self.coordinator.data["VP_VS1_KURVA_PM0"] = 0
        self.failed_readback_address = 847
        with self.assertRaisesRegex(HomeAssistantError, "Check the current value"):
            await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_PM0", -1)
        self.assertIsNone(self.coordinator.data["VP_VS1_KURVA_PM0"])
        self.assertEqual(self.requests, [(16, 847, 1, 127), (3, 847, 1, 127)])

    async def test_curve_readback_failure_marks_only_control_unavailable(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        self.failed_readback_address = 805
        self.requests.clear()
        with self.assertRaisesRegex(HomeAssistantError, "Check the current value"):
            await self.coordinator.async_set_curve_setting("VP_VS1_KURVA_LUTNING", 43)
        self.assertEqual(self.requests, [(16, 805, 1, 127), (3, 805, 1, 127)])
        self.assertIsNone(self.coordinator.data["VP_VS1_KURVA_LUTNING"])
        self.assertEqual(self.coordinator.data["VP_VS1_KURVA_RUM_NIVA"], 20.0)

    async def test_disconnect_reports_failure_and_reconnect_rereads_everything(self):
        self.coordinator.data = await self.coordinator._async_update_data()
        with patch.object(self.coordinator.client, "read_coils", new=AsyncMock(side_effect=OSError("disconnected"))):
            self.coordinator._last_reads.clear()
            with self.assertRaisesRegex(UpdateFailed, "disconnected"):
                await self.coordinator._async_update_data()
        self.requests.clear()
        await self.coordinator._async_update_data()
        self.assertEqual(len(self.requests), len(self.registers.REGISTERS) + 4)

    async def test_platform_outputs_availability_and_manual_climate_action(self):
        sensor, binary, climate, number = load_platforms(self.registers, self.transport)
        self.coordinator.data = await self.coordinator._async_update_data()
        entry = SimpleNamespace(entry_id="pump")
        hass = SimpleNamespace(data={"heat_pump_curve_optimizer": {
            entry.entry_id: SimpleNamespace(modbus=self.coordinator, alarm_history=None),
        }})
        entities = []
        await sensor.async_setup_entry(hass, entry, entities.extend)
        await binary.async_setup_entry(hass, entry, entities.extend)
        await climate.async_setup_entry(hass, entry, entities.extend)
        await number.async_setup_entry(hass, entry, entities.extend)
        pump_entities = entities[2:]  # The first two are the existing recommendation sensors.
        self.assertEqual(len(pump_entities), 44 + 109)
        self.assertEqual(len({entity._attr_unique_id for entity in pump_entities}), 44 + 109)
        alarm = next(entity for entity in pump_entities if entity.entity_id == "binary_sensor.vp_larm_101")
        self.assertTrue(alarm.is_on)
        self.assertEqual(alarm._attr_extra_state_attributes["alarm_category"], "A")
        outdoor = next(entity for entity in pump_entities if entity.entity_id == "sensor.vp_utetemperatur")
        self.assertTrue(outdoor.available)
        self.assertEqual(outdoor.native_value, 0)
        self.coordinator.data["VP_UTETEMPERATUR"] = None
        self.assertFalse(outdoor.available)
        control = next(
            entity for entity in pump_entities
            if entity.entity_id == "climate.vp_radiator_stopp_clim"
        )
        self.assertEqual(control.native_current_temperature, 20)
        await control.async_set_temperature(temperature=21)
        self.assertEqual(control.native_target_temperature, 21)
        curve_control = next(
            entity for entity in pump_entities
            if entity.entity_id == "number.vp_vs1_kurva_lutning"
        )
        self.assertEqual(curve_control.native_value, 42)
        self.assertEqual(curve_control._attr_native_min_value, 30)
        await curve_control.async_set_native_value(43)
        self.assertEqual(curve_control.native_value, 43)
        self.coordinator.last_update_success = False
        self.assertFalse(control.available)
        hass.data["heat_pump_curve_optimizer"][entry.entry_id].modbus = None
        entities = []
        await sensor.async_setup_entry(hass, entry, entities.extend)
        await binary.async_setup_entry(hass, entry, entities.extend)
        await climate.async_setup_entry(hass, entry, entities.extend)
        await number.async_setup_entry(hass, entry, entities.extend)
        self.assertEqual(len(entities), 2)

    async def test_entities_are_unavailable_until_first_modbus_read(self):
        sensor, binary, climate, number = load_platforms(self.registers, self.transport)
        register = self.registers.SENSORS[0]
        entities = [
            sensor.ModbusSensor(self.coordinator, register),
            binary.ModbusBinarySensor(self.coordinator, self.registers.BINARY_SENSORS[0]),
            climate.RadiatorStop(self.coordinator),
            number.CurveSetting(self.coordinator, register, 10, 25, 1),
        ]
        for entity in entities:
            self.assertFalse(entity.available)
        self.assertIsNone(entities[0].native_value)
        self.assertIsNone(entities[1].is_on)
        self.assertIsNone(entities[2].native_current_temperature)
        self.assertIsNone(entities[3].native_value)
        with self.assertRaisesRegex(HomeAssistantError, "no confirmed current reading"):
            await entities[2].async_set_temperature(temperature=21)

    async def test_alarm_history_sensor_exposes_active_and_persisted_clearances(self):
        sensor, _, _, _ = load_platforms(self.registers, self.transport)
        history = SimpleNamespace(
            active={101: "2026-12-13T10:00:00+00:00"},
            recent=[{
                "address": 101, "started": "2026-12-13T09:00:00+00:00",
                "cleared": "2026-12-13T09:30:00+00:00",
            }],
        )
        entry = SimpleNamespace(entry_id="pump")
        hass = SimpleNamespace(data={"heat_pump_curve_optimizer": {
            entry.entry_id: SimpleNamespace(
                modbus=self.coordinator, alarm_history=SimpleNamespace(history=history, ready=False)
            ),
        }})
        entities = []
        await sensor.async_setup_entry(hass, entry, entities.extend)
        history_sensor = next(
            entity for entity in entities if isinstance(entity, sensor.AlarmHistorySensor)
        )
        self.assertFalse(history_sensor.available)
        history_sensor.manager.ready = True
        self.assertTrue(history_sensor.available)
        self.assertEqual(history_sensor.native_value, 1)
        attributes = history_sensor.extra_state_attributes
        self.assertTrue(attributes["scandinavia_alarm_history"])
        self.assertEqual(attributes["active"]["101"], "2026-12-13T10:00:00+00:00")
        self.assertEqual(attributes["recent"][0]["name"], "Högt tryck gaskrets")


if __name__ == "__main__":
    unittest.main()

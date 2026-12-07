"""Configuration for read-only curve recommendations."""

from __future__ import annotations

from typing import Any

import probatio

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    DEFAULT_ROOM_TEMPERATURE_GUARDRAIL,
    DOMAIN,
    ROOM_TEMPERATURE_GUARDRAIL,
    MODBUS_ENABLED,
    MODBUS_HOST,
    MODBUS_PORT,
    MODBUS_DEVICE,
)

THERMOSTATS = "thermostats"
OUTDOOR = "outdoor_temp_entity"
SUPPLY = "supply_temp_entity"
SLOPE = "curve_slope_entity"
ROOM_LEVEL = "room_level_entity"
CALCULATION_INTERVAL = "calculation_interval_hours"
MODBUS_INPUTS = {
    OUTDOOR: "sensor.vp_utetemperatur",
    SUPPLY: "sensor.vp_framledning_tmp",
    SLOPE: "sensor.vp_vs1_kurva_lutning",
    ROOM_LEVEL: "sensor.vp_vs1_kurva_rum_niva",
}


def _schema(values: dict[str, Any], *, include_name: bool) -> probatio.Schema:
    """Build the input form, using only existing values as defaults."""
    def required(key: str) -> probatio.Required:
        return probatio.Required(key, default=values[key]) if key in values else probatio.Required(key)

    fields: dict[Any, Any] = {}
    if include_name:
        fields[probatio.Required("name", default=values.get("name", "Scandinavia 9000"))] = str
    fields[probatio.Required(MODBUS_ENABLED, default=values.get(MODBUS_ENABLED, False))] = bool
    fields[probatio.Optional(MODBUS_HOST, default=values.get(MODBUS_HOST, ""))] = str
    fields[probatio.Optional(MODBUS_PORT, default=values.get(MODBUS_PORT, 502))] = int
    fields[probatio.Optional(MODBUS_DEVICE, default=values.get(MODBUS_DEVICE, 127))] = int
    fields[required(THERMOSTATS)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="climate", multiple=True)
    )
    def sensor_key(key: str) -> probatio.Optional:
        return probatio.Optional(key, default=values[key]) if key in values else probatio.Optional(key)

    fields[sensor_key(OUTDOOR)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor")
    )
    fields[sensor_key(SUPPLY)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor")
    )
    fields[sensor_key(SLOPE)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["sensor", "number"])
    )
    fields[sensor_key(ROOM_LEVEL)] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["sensor", "number"])
    )
    fields[probatio.Required(
        CALCULATION_INTERVAL, default=values.get(CALCULATION_INTERVAL, 48)
    )] = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=24, max=72, step=24, unit_of_measurement="h"
        )
    )
    fields[probatio.Required(
        ROOM_TEMPERATURE_GUARDRAIL,
        default=values.get(
            ROOM_TEMPERATURE_GUARDRAIL, DEFAULT_ROOM_TEMPERATURE_GUARDRAIL
        ),
    )] = selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=0.5, max=5, step=0.5, unit_of_measurement="°C"
        )
    )
    return probatio.Schema(fields)


def _validate(user_input: dict[str, Any]) -> dict[str, str]:
    """Require at least one thermostat."""
    thermostats = user_input.get(THERMOSTATS, [])
    if not thermostats:
        return {"base": "thermostats_required"}
    if user_input.get(MODBUS_ENABLED, False):
        host = user_input.get(MODBUS_HOST, "")
        port = user_input.get(MODBUS_PORT, 502)
        device = user_input.get(MODBUS_DEVICE, 127)
        if (
            not isinstance(host, str) or not host.strip()
            or isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535
            or isinstance(device, bool) or not isinstance(device, int) or not 1 <= device <= 247
        ):
            return {"base": "modbus_invalid"}
    guardrail = user_input.get(ROOM_TEMPERATURE_GUARDRAIL)
    if guardrail is not None and (
        isinstance(guardrail, bool)
        or not isinstance(guardrail, (int, float))
        or not 0.5 <= guardrail <= 5
        or (guardrail - 0.5) % 0.5 != 0
    ):
        return {"base": "guardrail_invalid"}
    if not user_input.get(MODBUS_ENABLED, False) and any(
        not user_input.get(key) for key in MODBUS_INPUTS
    ):
        return {"base": "inputs_required"}
    return {}


def _settings(user_input: dict[str, Any]) -> dict[str, Any]:
    values = dict(user_input)
    if values.get(MODBUS_ENABLED, False):
        values[MODBUS_HOST] = values[MODBUS_HOST].strip()
        values.setdefault(MODBUS_PORT, 502)
        values.setdefault(MODBUS_DEVICE, 127)
        for key, entity_id in MODBUS_INPUTS.items():
            if not values.get(key):
                values[key] = entity_id
    return values


class HeatPumpCurveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Set up a read-only optimizer."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        """Return the options flow."""
        return HeatPumpCurveOptionsFlow()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Select thermostats and heat pump sensors."""
        errors = _validate(user_input) if user_input is not None else {}
        if user_input is not None and not errors:
            return self.async_create_entry(title=user_input["name"], data=_settings(user_input))
        return self.async_show_form(
            step_id="user", data_schema=_schema(user_input or {}, include_name=True), errors=errors
        )


class HeatPumpCurveOptionsFlow(config_entries.OptionsFlow):
    """Change the inputs without changing the existing entry identity."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        """Select the inputs used for recommendations."""
        errors = _validate(user_input) if user_input is not None else {}
        if user_input is not None and not errors:
            return self.async_create_entry(
                title="",
                data=_settings(user_input),
            )
        values = {**self.config_entry.data, **self.config_entry.options, **(user_input or {})}
        return self.async_show_form(
            step_id="init", data_schema=_schema(values, include_name=False), errors=errors
        )

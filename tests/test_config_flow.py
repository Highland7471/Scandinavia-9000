"""Exercise form schemas using Home Assistant's schema validator."""

import asyncio
import importlib
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import patch

try:
    import probatio
except ImportError:
    probatio = None


ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "heat_pump_curve_optimizer"
PACKAGE = "_curve_flow_test"


def load_config_flow():
    package = ModuleType(PACKAGE)
    package.__path__ = [str(ROOT)]

    class Flow:
        def __init_subclass__(cls, **kwargs):
            super().__init_subclass__()

        def async_create_entry(self, **kwargs):
            return {"type": "create_entry", **kwargs}

        def async_show_form(self, **kwargs):
            return {"type": "form", **kwargs}

    class EntitySelector:
        def __init__(self, config):
            self.config = config

        def __call__(self, value):
            if self.config.get("multiple"):
                return probatio.Schema([str])(value)
            return probatio.Schema(str)(value)

        def serialize(self):
            return {"selector": {"entity": self.config}}

    class NumberSelector:
        def __init__(self, config):
            self.config = config

        def serialize(self):
            return {"selector": {"number": self.config}}

    config_entries = ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object
    config_entries.ConfigFlow = Flow
    config_entries.OptionsFlow = Flow
    core = ModuleType("homeassistant.core")
    core.callback = lambda func: func
    data_entry_flow = ModuleType("homeassistant.data_entry_flow")
    data_entry_flow.FlowResult = dict
    selectors = ModuleType("homeassistant.helpers.selector")
    selectors.EntitySelector = EntitySelector
    selectors.EntitySelectorConfig = dict
    selectors.NumberSelector = NumberSelector
    selectors.NumberSelectorConfig = dict
    modules = {
        PACKAGE: package,
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.config_entries": config_entries,
        "homeassistant.core": core,
        "homeassistant.data_entry_flow": data_entry_flow,
        "homeassistant.helpers": ModuleType("homeassistant.helpers"),
        "homeassistant.helpers.selector": selectors,
    }
    with patch.dict(sys.modules, modules):
        return importlib.import_module(f"{PACKAGE}.config_flow"), (EntitySelector, NumberSelector)


@unittest.skipUnless(probatio is not None, "Home Assistant's probatio dependency is not installed")
class ConfigFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.flow, cls.selector = load_config_flow()

    def test_form_serializes_with_home_assistant_validator(self):
        schema = self.flow._schema({}, include_name=True)
        fields = probatio.to_field_list(
            schema,
            custom_serializer=lambda item: (
                item.serialize()
                if isinstance(item, self.selector)
                else probatio.UNSUPPORTED
            ),
        )
        self.assertEqual(len(fields), 8)
        self.assertEqual(fields[0]["name"], "name")
        self.assertEqual(fields[0]["default"], "Scandinavia 9000")
        self.assertEqual(fields[-2]["name"], "calculation_interval_hours")
        self.assertEqual(fields[-2]["default"], 48)
        self.assertEqual(fields[-1]["name"], "room_temperature_guardrail")
        self.assertEqual(fields[-1]["default"], 2.0)

    def test_validation_requires_a_thermostat(self):
        self.assertEqual(self.flow._validate({})["base"], "thermostats_required")

    def test_validation_rejects_guardrails_outside_configured_steps(self):
        for value in (0, 0.75, 5.5, True):
            with self.subTest(value=value):
                self.assertEqual(self.flow._validate({
                    "thermostats": ["climate.a"],
                    "room_temperature_guardrail": value,
                })["base"], "guardrail_invalid")

    def test_options_replace_obsolete_settings(self):
        flow = self.flow.HeatPumpCurveOptionsFlow()
        flow.config_entry = SimpleNamespace(
            data={"outdoor_temp_entity": "sensor.outdoor"},
            options={"valve_entities": ["sensor.old"], "enable_auto_control": True},
        )
        result = asyncio.run(flow.async_step_init({
            "thermostats": ["climate.a"],
            "outdoor_temp_entity": "sensor.outdoor",
            "supply_temp_entity": "sensor.supply",
            "curve_slope_entity": "sensor.slope",
            "room_level_entity": "sensor.room_level",
            "calculation_interval_hours": 48,
            "room_temperature_guardrail": 2.0,
        }))
        self.assertEqual(result["data"], {
            "thermostats": ["climate.a"],
            "outdoor_temp_entity": "sensor.outdoor",
            "supply_temp_entity": "sensor.supply",
            "curve_slope_entity": "sensor.slope",
            "room_level_entity": "sensor.room_level",
            "calculation_interval_hours": 48,
            "room_temperature_guardrail": 2.0,
        })
        self.assertNotIn("enable_auto_control", result["data"])


if __name__ == "__main__":
    unittest.main()

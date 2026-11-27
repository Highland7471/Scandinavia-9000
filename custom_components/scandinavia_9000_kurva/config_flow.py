"""Config flow for Heat Pump Curve Optimizer"""
from typing import Any, Dict, Optional
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector, entity_registry
from homeassistant.const import CONF_ENTITY_ID

DOMAIN = "heat_pump_curve_optimizer"


class HeatPumpCurveConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Heat Pump Curve Optimizer."""
    
    VERSION = 1
    
    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        """Return the options flow handler."""
        return HeatPumpCurveOptionsFlow(config_entry)
    
    async def async_step_user(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle the initial step - Basic configuration."""
        
        errors: Dict[str, str] = {}
        
        if user_input is not None:
            # Validate required fields
            if not user_input.get("heat_pump_entity"):
                errors["heat_pump_entity"] = "heat_pump_required"
            elif not user_input.get("outdoor_temp_entity"):
                errors["outdoor_temp_entity"] = "outdoor_temp_required"
            else:
                # Store data and continue to room temperature selection
                self.config_data = user_input
                return await self.async_step_rooms()
        
        schema = vol.Schema({
            vol.Required("name", default="Heat Pump Curve"): str,
            vol.Required("heat_pump_entity"): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="climate",
                    device_class="heat_pump"
                )
            ),
            vol.Required("outdoor_temp_entity"): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="sensor",
                    device_class="temperature"
                )
            ),
            vol.Optional("target_temp", default=21): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=15,
                    max=30,
                    step=0.5,
                    unit_of_measurement="°C"
                )
            ),
        })
        
        return self.async_show_form(
            step_id="user",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "step_description": "Select your heat pump and outdoor temperature sensor."
            }
        )
    
    async def async_step_rooms(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle room temperature sensor selection step."""
        
        errors: Dict[str, str] = {}
        
        if user_input is not None:
            # Merge with previous data
            self.config_data.update(user_input)
            return await self.async_step_control()
        
        schema = vol.Schema({
            vol.Optional("room_temp_entities", default=[]): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="sensor",
                    device_class="temperature",
                    multiple=True
                )
            ),
            vol.Optional("room_names", default=""): str,
        })
        
        return self.async_show_form(
            step_id="rooms",
            data_schema=schema,
            description_placeholders={
                "step_description": "Select room temperature sensors (at least 1, recommended 3).\n"
                                    "Optionally name them (comma-separated, e.g., 'Living Room, Bedroom, Kitchen')."
            }
        )
    
    async def async_step_control(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle control entities selection step."""
        
        errors: Dict[str, str] = {}
        
        if user_input is not None:
            # Merge with previous data
            self.config_data.update(user_input)
            return await self.async_step_advanced()
        
        schema = vol.Schema({
            vol.Optional("control_entities", default=[]): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["number", "climate"],
                    multiple=True
                )
            ),
            vol.Optional("enable_auto_control", default=False): selector.BooleanSelector(),
        })
        
        return self.async_show_form(
            step_id="control",
            data_schema=schema,
            description_placeholders={
                "step_description": "Select entities to control:\n"
                                    "- number entities for supply temperature setpoint\n"
                                    "- climate entities for heating mode\n"
                                    "Leave empty to use manual mode (recommendations only)."
            }
        )
    
    async def async_step_advanced(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Handle advanced settings."""
        
        if user_input is not None:
            # Merge final settings
            self.config_data.update(user_input)
            return self.async_create_entry(
                title=self.config_data.get("name", "Heat Pump Curve"),
                data=self.config_data
            )
        
        schema = vol.Schema({
            vol.Optional("min_supply_temp", default=30): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=20,
                    max=50,
                    step=1,
                    unit_of_measurement="°C"
                )
            ),
            vol.Optional("max_supply_temp", default=70): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=50,
                    max=85,
                    step=1,
                    unit_of_measurement="°C"
                )
            ),
            vol.Optional("optimization_mode", default="balanced"): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=["comfort", "efficiency", "balanced"],
                    translation_key="optimization_mode"
                )
            ),
            vol.Optional("update_interval", default=300): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=60,
                    max=3600,
                    step=30,
                    unit_of_measurement="seconds"
                )
            ),
        })
        
        return self.async_show_form(
            step_id="advanced",
            data_schema=schema,
            description_placeholders={
                "step_description": "Configure advanced settings for curve optimization."
            }
        )


class HeatPumpCurveOptionsFlow(config_entries.OptionsFlow):
    """Handle options flow for Heat Pump Curve Optimizer."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: Optional[Dict[str, Any]] = None
    ) -> FlowResult:
        """Manage the options."""
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        # Get current settings from config entry
        current_data = self.config_entry.data or {}
        
        schema = vol.Schema({
            vol.Optional(
                "heat_pump_entity",
                default=current_data.get("heat_pump_entity", "")
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="climate",
                    device_class="heat_pump"
                )
            ),
            vol.Optional(
                "outdoor_temp_entity",
                default=current_data.get("outdoor_temp_entity", "")
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="sensor",
                    device_class="temperature"
                )
            ),
            vol.Optional(
                "room_temp_entities",
                default=current_data.get("room_temp_entities", [])
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain="sensor",
                    device_class="temperature",
                    multiple=True
                )
            ),
            vol.Optional(
                "control_entities",
                default=current_data.get("control_entities", [])
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(
                    domain=["number", "climate"],
                    multiple=True
                )
            ),
            vol.Optional(
                "enable_auto_control",
                default=current_data.get("enable_auto_control", False)
            ): selector.BooleanSelector(),
            vol.Optional(
                "target_temp",
                default=current_data.get("target_temp", 21)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=15,
                    max=30,
                    step=0.5,
                    unit_of_measurement="°C"
                )
            ),
            vol.Optional(
                "min_supply_temp",
                default=current_data.get("min_supply_temp", 30)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=20,
                    max=50,
                    step=1,
                    unit_of_measurement="°C"
                )
            ),
            vol.Optional(
                "max_supply_temp",
                default=current_data.get("max_supply_temp", 70)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=50,
                    max=85,
                    step=1,
                    unit_of_measurement="°C"
                )
            ),
            vol.Optional(
                "optimization_mode",
                default=current_data.get("optimization_mode", "balanced")
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=["comfort", "efficiency", "balanced"],
                    translation_key="optimization_mode"
                )
            ),
            vol.Optional(
                "update_interval",
                default=current_data.get("update_interval", 300)
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=60,
                    max=3600,
                    step=30,
                    unit_of_measurement="seconds"
                )
            ),
        })

        return self.async_show_form(
            step_id="init",
            data_schema=schema,
            description_placeholders={
                "step_description": "🔧 Uppdatera Heat Pump Curve Optimizer-inställningar.\n\n"
                                    "✓ Värmepump/termostat\n"
                                    "✓ Uttemperatursensor\n"
                                    "✓ Rumsensorer (välj från dropdownlista)\n"
                                    "✓ Styrbara entiteter\n"
                                    "✓ Avancerade inställningar"
            }
        )

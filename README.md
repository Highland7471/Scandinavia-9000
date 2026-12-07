# Scandinavia 9000

A Home Assistant custom integration that recommends, but **never changes**, a
heat pump's curve setting at 0 °C outdoor temperature. It can be used with any
heat pump exposing the necessary entities, including other heat pumps with a
CCVPRO 2 System 1 control system. The required temperatures, curve settings and
thermostat data must be available as Home Assistant entities. Home Assistant
2026.11 or newer is required.

Copy `custom_components/heat_pump_curve_optimizer` to Home Assistant's
`config/custom_components/heat_pump_curve_optimizer` and restart Home Assistant.
Then add **Scandinavia 9000** under Settings > Devices & services.
Alternatively, add this repository as a custom HACS integration.

The dashboard card is bundled with the integration and updates with it. In
storage mode, the integration registers the card resource automatically and
replaces an existing `/local/varmekurva-card.js` resource. With YAML resources,
register `/heat_pump_curve_optimizer/varmekurva-card.js` as a JavaScript module.
Reload the browser after installation or an update.

Select one or more room thermostats, an outdoor temperature sensor, an actual
supply temperature sensor, the curve setting at 0 °C outdoor and the curve's
room-level setting. Temperatures must be in °C. A thermostat is included only
when its current temperature, target, `hvac_action` (`idle` or `heating`) and
the configured heating-history window are available. Rooms without usable data are excluded
individually; if no rooms qualify, the recommendation reports insufficient
data. `VP_VS1_KURVA_LUTNING` sets the flow-temperature target at 0 °C outdoor
and shapes the curve. `VP_VS1_KURVA_RUM_NIVA` shifts the curve in parallel;
when a room sensor is enabled, it also represents the desired room temperature.

The integration tracks each thermostat's heating time over a rolling configured
window and selects the room with the highest heating share as the priority
room. For that room, the recommendation increases the 0 °C curve setting by
one if it is more than 0.5 °C below target, decreases it by one if it is more
than 0.5 °C above target, and otherwise decreases it when its `heating` share
is below 90%. It holds the setting when the priority room is near target and
heating at least 90% of the time.

Before recommending a decrease, the other valid rooms act as a guardrail: a
decrease is blocked if any of them is colder than target by more than the
configured limit. The default is 2 °C; the limit is configurable from 0.5 to
5 °C in 0.5 °C steps. Outdoor, supply and room-level temperatures are shown as
diagnostics.

The recommendation and status appear as sensors. Status attributes include
the selected priority room, measured heating shares, inputs and any reasons
for excluding rooms. At startup, the integration imports available thermostat
history from Home Assistant Recorder; persisted integration history is retained
as a fallback. Rooms without a complete, valid configured window remain excluded.
History is persisted across Home Assistant restarts. After startup,
recommendations are recalculated at the configured interval (24, 48 or 72
hours); the default is 48 hours. The same interval determines the heating
history used for each recommendation. The integration retains up to 72 hours
of history; when increasing the interval, rooms remain excluded until enough
valid history is available. Interruptions of at most five minutes are excluded
from both the heating time and measured coverage without discarding earlier
history; heating percentages use the measured time only. Longer interruptions
require a new complete window. The last recommendation remains visible between calculations.
The displayed room heating times and percentages refresh hourly; the priority
room and recommendation remain those from the last recommendation calculation.
The status sensor's `priority_heating_fraction` records the fraction used for
that recommendation, and `issues` describes its inputs; `rooms` and heating
history coverage contain the latest hourly values.

Existing installations of the older optimizer must open **Configure** and
select the new inputs. Old automatic-control settings are not used; the old
climate and number platforms are no longer loaded.

Versions use `YYYY.MM.sequence`. The sequence starts at 1 each month and
increments with each published change; for example, `2026.12.1`, then
`2026.12.2`.

For Swedish configuration instructions see
[CONFIGURATION_INSTRUCTIONS.md](CONFIGURATION_INSTRUCTIONS.md).
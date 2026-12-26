# Scandinavia 9000

> **Work in progress:** This project is under active development. More features
> will be added step by step.

A Home Assistant custom integration that recommends, but **never automatically changes**, a
heat pump's curve setting at 0 °C outdoor temperature. It can be used with any
heat pump exposing the necessary entities, including other heat pumps with a
CCVPRO 2 System 1 control system. The required temperatures, curve settings and
thermostat data must be available as Home Assistant entities. Optional direct
Modbus TCP provides the CCVPRO 2 pump entities itself. Home Assistant
2026.11 or newer is required.

Copy `custom_components/heat_pump_curve_optimizer` to Home Assistant's
`config/custom_components/heat_pump_curve_optimizer` and restart Home Assistant.
Then add **Scandinavia 9000** under Settings > Devices & services.
Alternatively, add this repository as a custom HACS integration.

The dashboard cards and the heat-pump diagram image are bundled with the
integration and update with it. In storage mode, the integration registers all
five card resources automatically and replaces an existing
`/local/varmekurva-card.js` resource. With YAML resources, register
`/heat_pump_curve_optimizer/varmekurva-card.js`,
`/heat_pump_curve_optimizer/varmekurva-controls-card.js`,
`/heat_pump_curve_optimizer/alarm-card.js`,
`/heat_pump_curve_optimizer/runtime-card.js`, and
`/heat_pump_curve_optimizer/heat-pump-card.js` as JavaScript modules. The
diagram image is served by the integration at
`/heat_pump_curve_optimizer/heat-pump-diagram.jpg`.
Reload the browser after installation or an update.

The `custom:scandinavia-heat-pump-card` displays the bundled CCVPRO 2 diagram
with current temperatures and operating indicators. Pump arrows match the
diagram direction and turn green while running or gray while inactive. The
compressor indicator uses a wider, curved arrow. The electric heater's
background is green while running, retains its original light gray while off,
and turns amber when its status is unknown. The hot-water diverter valve shows
the lower triangle in green when on and the upper one when off; neither is
green if the state is unknown:

```yaml
type: custom:scandinavia-heat-pump-card
```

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
automatic-control platforms are not restored.

## Direct Modbus TCP (optional)

Enable **Use direct Modbus TCP** under Configure and enter the pump's host,
port (default 502) and device address (default 127). Existing entries keep
using their selected entities until this is enabled. In direct mode, blank
sensor selections default to the migrated outdoor, supply, slope and room-level
entities; explicit selections are retained.

This migrates the existing pump YAML profile: 24 sensors, 11 operating/summary
alarm binary sensors and `climate.vp_radiator_stopp_clim`. Registers are already
zero-based; signed 16-bit temperatures use scale 0.1 and 32-bit counters use
high-word-first ordering. The existing names, units and state classes are
retained. Reads run approximately every 60 seconds, including `binary_sensor.vp_cp`.
The connection uses a 5-second startup delay, a 50-millisecond inter-message
wait and a 10-second timeout to leave time for the Modbus gateway between requests.
The first Modbus read runs in the background after integration setup. Pump
entities remain unavailable until their values have been read; a failed read
is logged and subsequent polling retries it.

Curve recommendations remain read-only. A manual temperature action on the
radiator-stop climate entity writes 10–25 °C to register 603 using function 16,
followed by readback. Its current and target temperatures both represent the
same setpoint, just as in the YAML; no room measurement or automatic HVAC
switching is implied.

The separate `custom:scandinavia-alarm-card` shows summary alarms A–E and
active or unknown individual alarms from the CCVPRO 2 Modbus list. Summary
alarms use Home Assistant's state-coloured glance indicators; an unknown summary
status is also reported explicitly. Direct
Modbus reads the retained 109 individual alarms in four blocks every 60
seconds; failed reads are unknown, not inactive. Alarms for district heating,
solar, cooling and the brine/cold side are excluded for all users. The blocks
can include their addresses, but those bits are discarded. Some alarms apply only to
optional equipment. Active alarms are shown in red with their observed start
time when known; the five most recently cleared alarms are shown in green with
their observed clearance times. The integration stores the ten most recent
clearances in Home Assistant's persistent integration storage and imports
available Recorder history on setup (up to 365 days). Recorder retention and
excluded entities limit what can be imported. A status lost during a
communication gap is unknown: a clearance during that gap cannot be dated
and is not recorded as a confirmed event. Polling means timestamps describe
when the integration observed a change, not the exact time at the pump.
The card does not acknowledge or reset alarms. Alarm readings have been tested
with a simulator, not verified against a physical heat pump.

```yaml
type: custom:scandinavia-alarm-card
```

The `custom:scandinavia-runtime-card` shows the controller, compressor and
auxiliary lifetime hours and lifetime compressor starts. It also shows starts
and compressor runtime since midnight in Home Assistant's time zone, plus
runtime divided by starts. It reads the existing entities and Recorder history;
both counters need a valid recorded value at midnight. Missing history,
unavailable current values and counter resets are reported as unavailable.
The compressor runtime counter has one-hour resolution, so daily hours and the
calculated minutes per start are approximate. A run crossing midnight also
affects the calculated average, and the average is undefined with zero starts.

```yaml
type: custom:scandinavia-runtime-card
```

When direct Modbus is enabled, add a separate `custom:varmekurva-controls-card`
to any dashboard view to show manual controls for curve slope (register 805,
30–50 in steps of 1) and room level / parallel shift (register 801, 15–25 °C
in steps of 0.1). These are guardrails selected for this integration, not
manufacturer-confirmed hardware limits; the slope range reflects the manual's
reference values. Each setting is written only after pressing **Save**, using
function 16, and is read back before success is reported. A missing current
reading blocks a write; an unverified write is reported as a failure. No
automatic curve adjustment is performed.

```yaml
type: custom:varmekurva-controls-card
```

For the six individual curve corrections, add a separate card:

```yaml
type: custom:varmekurva-breakpoints-card
```

In direct Modbus mode it exposes the existing holding registers 844–849 at
−30, −20, −10, 0, +6 and +12 °C outdoor. Each correction is saved separately
and verified by reading the register back. The integration limits corrections
to −5…+5 °C in 0.1 °C steps; the range follows the manual and the step follows
the register scale. Register writability and the precise effect of corrections
between points have not been verified on a physical pump. This card does not
change the plotted curve or the automatic recommendation, and it does not
write anything until Save is pressed.

Before enabling direct mode, back up the YAML, remove **only the pump's hub**
(`Varmepump`, including its climate, sensors and binary sensors), check the
Home Assistant configuration, and restart. Keep the separate electricity
meter hub (`Värmepump-el`) under `modbus:`. The integration refuses to connect
to an endpoint still configured in YAML or another Scandinavia entry.
Names suggest the same entity IDs, but user-renamed or already registered
entities may differ: verify IDs, readings, history, dashboards and automations
after migration before using manual control. Do not delete existing registry
entries to force IDs.

Rollback: disable direct mode, restore the saved pump YAML hub, check the
configuration and restart. The new registry entries may reserve the IDs; use
the entity registry UI to resolve any conflicts and verify all references.
See [Swedish migration instructions](CONFIGURATION_INSTRUCTIONS.md).

Versions use `YYYY.MM.sequence`. The sequence starts at 1 each month and
increments with each published change; for example, `2026.12.1`, then
`2026.12.2`.

For Swedish configuration instructions see
[CONFIGURATION_INSTRUCTIONS.md](CONFIGURATION_INSTRUCTIONS.md).

For the CCVPRO 2 reference manual, see
[Technical reference material](docs/reference-materials.md).
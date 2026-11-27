# YAML Konfiguration - Manual Setup (Advanced)

> Om du föredrar att skippa GUI och skriva YAML direkt, använd denna guide.

---

## 🎯 Minimal YAML-Konfiguration

För användare som vill konfigurera via `configuration.yaml`:

```yaml
# configuration.yaml

# Lägg till denna rad
homeassistant:
  packages:
    heat_pump: !include packages/heat_pump.yaml

# Eller i en egen integration config
```

---

## 📄 Komplett YAML-Exempel

Filen: `packages/heat_pump.yaml`

```yaml
# Heat Pump Curve Optimizer - YAML Configuration
# För Scandinavia 9000 med 3 rumsgivare

##############################################
# INPUT HELPERS - Manuell styrning
##############################################

input_number:
  heat_pump_target_temperature:
    name: "Heat Pump Target Temperature"
    description: "Önskad inomhustemperatur"
    min: 15
    max: 30
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:thermometer
    restore: true
    initial: 21
  
  heat_pump_comfort_factor:
    name: "Comfort Factor"
    description: "Justera mellan effektivitet och komfort (-5 till +5)"
    min: -5
    max: 5
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:sofa
    restore: true
    initial: 0
  
  heat_pump_efficiency_factor:
    name: "Efficiency Factor"
    description: "Prioritera energieffektivitet (-5 till +5)"
    min: -5
    max: 5
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:lightning-bolt
    restore: true
    initial: 0
  
  heat_pump_min_supply:
    name: "Minimum Supply Temperature"
    min: 20
    max: 50
    step: 1
    unit_of_measurement: "°C"
    icon: mdi:thermometer-low
    restore: true
    initial: 30
  
  heat_pump_max_supply:
    name: "Maximum Supply Temperature"
    min: 50
    max: 85
    step: 1
    unit_of_measurement: "°C"
    icon: mdi:thermometer-high
    restore: true
    initial: 70

input_select:
  heat_pump_mode:
    name: "Heat Pump Optimization Mode"
    description: "Välj optimeringsläge"
    options:
      - comfort
      - efficiency
      - balanced
    icon: mdi:cog
    restore: true
    initial: balanced

input_text:
  heat_pump_room_names:
    name: "Room Names"
    description: "Rumsnamn (comma-separated): Living Room, Bedroom, Kitchen"
    max: 255
    restore: true
    initial: "Living Room, Bedroom, Kitchen"

##############################################
# TEMPLATES - Beräkningar
##############################################

template:
  - sensor:
      - name: "Heat Pump Outdoor Temp"
        unit_of_measurement: "°C"
        device_class: temperature
        state: "{{ state_attr('weather.home', 'temperature') | float(0) | round(1) }}"
        icon: mdi:cloud-thermometer
      
      - name: "Heat Pump Avg Room Temp"
        unit_of_measurement: "°C"
        device_class: temperature
        state: >
          {% set temps = [
            states('sensor.living_room_temp') | float(0),
            states('sensor.bedroom_temp') | float(0),
            states('sensor.kitchen_temp') | float(0)
          ] %}
          {{ (temps | sum / temps | length) | round(1) }}
        icon: mdi:home-thermometer
      
      - name: "Heat Pump Heating Demand"
        unit_of_measurement: "%"
        state: >
          {% set target = states('input_number.heat_pump_target_temperature') | float(21) %}
          {% set current = states('sensor.heat_pump_avg_room_temp') | float(21) %}
          {% set demand = ((target - current) / 10 + 0.5) * 100 %}
          {{ (demand | float(0) | max(0) | min(100)) | round(1) }}
        icon: mdi:fire
      
      - name: "Heat Pump Base Supply Temp"
        unit_of_measurement: "°C"
        state: >
          {% set outdoor = states('sensor.heat_pump_outdoor_temp') | float(0) %}
          {% if outdoor <= -20 %}
            60
          {% elif outdoor <= -15 %}
            {{ (60 + (outdoor + 20) * 0.6) | round(1) }}
          {% elif outdoor <= -10 %}
            {{ (57 + (outdoor + 15) * 0.6) | round(1) }}
          {% elif outdoor <= -5 %}
            {{ (54 + (outdoor + 10) * 0.6) | round(1) }}
          {% elif outdoor <= 0 %}
            {{ (51 + (outdoor + 5) * 0.6) | round(1) }}
          {% elif outdoor <= 5 %}
            {{ (48 + outdoor * 0.6) | round(1) }}
          {% elif outdoor <= 10 %}
            {{ (45 + (outdoor - 5) * 0.6) | round(1) }}
          {% elif outdoor <= 15 %}
            {{ (42 + (outdoor - 10) * 0.6) | round(1) }}
          {% elif outdoor <= 20 %}
            {{ (40 + (outdoor - 15) * 0.4) | round(1) }}
          {% else %}
            38
          {% endif %}
        icon: mdi:chart-line
      
      - name: "Heat Pump Recommended Supply Temp"
        unit_of_measurement: "°C"
        device_class: temperature
        state: >
          {% set base = states('sensor.heat_pump_base_supply_temp') | float(45) %}
          {% set target = states('input_number.heat_pump_target_temperature') | float(21) %}
          {% set current = states('sensor.heat_pump_avg_room_temp') | float(21) %}
          {% set comfort_adj = (target - current) * 3 %}
          {% set comfort_factor = states('input_number.heat_pump_comfort_factor') | float(0) %}
          {% set eff_factor = states('input_number.heat_pump_efficiency_factor') | float(0) %}
          {% set demand = states('sensor.heat_pump_heating_demand') | float(0) %}
          {% set demand_adj = (demand - 50) * 0.1 %}
          {% set final = base + comfort_adj + comfort_factor + eff_factor + demand_adj %}
          {% set min_temp = states('input_number.heat_pump_min_supply') | float(30) %}
          {% set max_temp = states('input_number.heat_pump_max_supply') | float(70) %}
          {{ (final | float(45) | max(min_temp) | min(max_temp)) | round(1) }}
        icon: mdi:target-temperature

##############################################
# AUTOMATIONS
##############################################

automation:
  
  # Autouppdatering av värmepump (manual version)
  - alias: "Heat Pump - Update Supply Temperature"
    description: "Skicka uppdaterad tillopptemperatur till värmepumpen"
    trigger:
      - platform: state
        entity_id: sensor.heat_pump_recommended_supply_temp
    condition:
      - condition: state
        entity_id: input_boolean.heat_pump_auto_control
        state: "on"
    action:
      - service: number.set_value
        target:
          entity_id: number.heat_pump_supply_setpoint
        data:
          value: "{{ states('sensor.heat_pump_recommended_supply_temp') | float(45) }}"
      - service: logbook.log
        data:
          name: "Heat Pump"
          message: "Supply temp set to {{ states('sensor.heat_pump_recommended_supply_temp') }}°C (Outdoor: {{ states('sensor.heat_pump_outdoor_temp') }}°C)"
  
  # Nattläge
  - alias: "Heat Pump - Night Mode"
    description: "Sänk temperatur på kvällen"
    trigger:
      - platform: time
        at: "22:00:00"
    action:
      - service: input_number.set_value
        target:
          entity_id: input_number.heat_pump_target_temperature
        data:
          value: 19
      - service: persistent_notification.create
        data:
          title: "🌙 Värmepump Nattläge"
          message: "Måltemperatur sänkt till 19°C"
  
  # Morgonläge
  - alias: "Heat Pump - Morning Mode"
    description: "Höj temperatur på morgonen"
    trigger:
      - platform: time
        at: "06:30:00"
    action:
      - service: input_number.set_value
        target:
          entity_id: input_number.heat_pump_target_temperature
        data:
          value: 21
      - service: persistent_notification.create
        data:
          title: "☀️ Värmepump Morgonläge"
          message: "Måltemperatur höjd till 21°C"
  
  # Kallväderboost
  - alias: "Heat Pump - Cold Weather Protection"
    description: "Öka värmning vid extremkyla"
    trigger:
      - platform: numeric_state
        entity_id: sensor.heat_pump_outdoor_temp
        below: -15
    action:
      - service: input_number.set_value
        target:
          entity_id: input_number.heat_pump_comfort_factor
        data:
          value: 3
      - service: persistent_notification.create
        data:
          title: "❄️ Kallväderläge Aktiverat"
          message: "Värmejusteringen ökad (Utetemp: {{ states('sensor.heat_pump_outdoor_temp') }}°C)"
  
  - alias: "Heat Pump - Cold Weather Off"
    description: "Stäng av kallväderläge när det blir varmare"
    trigger:
      - platform: numeric_state
        entity_id: sensor.heat_pump_outdoor_temp
        above: -10
    action:
      - service: input_number.set_value
        target:
          entity_id: input_number.heat_pump_comfort_factor
        data:
          value: 0
      - service: persistent_notification.create
        data:
          title: "☀️ Kallväderläge Inaktiverat"
          message: "Normal värmejustering återställd"

##############################################
# OPTIONAL: Input Boolean för Autostyrning
##############################################

input_boolean:
  heat_pump_auto_control:
    name: "Heat Pump Auto Control"
    description: "Aktivera automatisk styrning av värmepump"
    icon: mdi:auto-fix
    initial: false
```

---

## 🎨 Dashboard YAML

För att visualisera allt på ett dashboard, skapa denna view:

```yaml
# Paste in Home Assistant Lovelace Editor

views:
  - title: Heat Pump
    path: heat-pump
    icon: mdi:hvac
    cards:
      
      # Main thermostat
      - type: thermostat
        entity: climate.heat_pump_curve
        theme: default
      
      # Current status
      - type: entities
        title: "🌡️ Temperature Status"
        entities:
          - entity: sensor.heat_pump_outdoor_temp
            name: Outdoor
          - entity: sensor.living_room_temp
            name: Living Room
          - entity: sensor.bedroom_temp
            name: Bedroom
          - entity: sensor.kitchen_temp
            name: Kitchen
          - entity: sensor.heat_pump_avg_room_temp
            name: Average
      
      # Supply temperature
      - type: gauge
        title: "Recommended Supply Temperature"
        entity: sensor.heat_pump_recommended_supply_temp
        min: 30
        max: 70
        theme: default
        needle: true
      
      # Heating demand
      - type: gauge
        title: "Heating Demand"
        entity: sensor.heat_pump_heating_demand
        min: 0
        max: 100
        unit_of_measurement: "%"
        theme: default
      
      # Manual controls
      - type: entities
        title: "⚙️ Manual Controls"
        entities:
          - entity: input_number.heat_pump_target_temperature
            name: Target Temperature
          - entity: input_number.heat_pump_comfort_factor
            name: Comfort Factor
          - entity: input_number.heat_pump_efficiency_factor
            name: Efficiency Factor
          - entity: input_select.heat_pump_mode
            name: Optimization Mode
          - entity: input_boolean.heat_pump_auto_control
            name: Auto Control
      
      # Statistics
      - type: custom:bar-card
        title: "Supply Temperature Range"
        entities:
          - entity: input_number.heat_pump_min_supply
            name: Min
            color: rgba(0, 150, 255, 0.5)
          - entity: sensor.heat_pump_recommended_supply_temp
            name: Recommended
            color: rgba(0, 200, 0, 0.8)
          - entity: input_number.heat_pump_max_supply
            name: Max
            color: rgba(255, 150, 0, 0.5)
```

---

## ✅ Verifiering

Efter att ha lagt till YAML, verifiera:

1. Settings → System → Restart Home Assistant
2. Developer Tools → States → Sök efter `input_number.heat_pump_*`
3. Du bör se alla helpers
4. Testa: Ändra `heat_pump_target_temperature` → Se `heat_pump_recommended_supply_temp` ändras

---

## 🔄 Nästa Steg

- Redigera entity-ID:er för dina sensorer
- Justera automations för ditt schema
- Lägg till dashboard-vyn
- Testa manuell styrning först
- Aktivera autostyrning när du är säker

---

**Provat?** Kom tillbaka med resultat eller frågor!

# Automation Examples - Heat Pump Curve Optimizer

## 🤖 Praktiska Automationsmall

### **Automation 1: Automatisk Värmejustering vid Kallväder**

```yaml
automation:
  - alias: "Heat Pump - Cold Weather Boost"
    description: "Öka värmejusteringen när det blir mycket kallt"
    trigger:
      - platform: numeric_state
        entity_id: sensor.outdoor_temperature
        below: -15
    action:
      - service: number.set_value
        target:
          entity_id: number.heat_pump_curve_offset
        data:
          value: 3  # +3°C extra justeringen
      - service: persistent_notification.create
        data:
          title: "Värmepump - Kallväderläge"
          message: "Temperaturkompensation aktiverad ({{ state_attr('sensor.outdoor_temperature', 'value') }}°C)"
```

---

### **Automation 2: Nattläge - Lägre Temperatur**

```yaml
automation:
  - alias: "Heat Pump - Night Mode"
    description: "Sänk måltemperatur på natten"
    trigger:
      - platform: time
        at: "22:00:00"
    action:
      - service: climate.set_temperature
        target:
          entity_id: climate.heat_pump_curve
        data:
          temperature: 19  # 2°C lägre på natten
      - service: logbook.log
        data:
          name: "Heat Pump"
          message: "Nattläge aktiverat"
  
  - alias: "Heat Pump - Morning Mode"
    trigger:
      - platform: time
        at: "06:00:00"
    action:
      - service: climate.set_temperature
        target:
          entity_id: climate.heat_pump_curve
        data:
          temperature: 21  # Tillbaka till 21°C
```

---

### **Automation 3: Smartare Värmning baserat på Hemstatus**

```yaml
automation:
  - alias: "Heat Pump - Nobody Home"
    description: "Sänk värme när alla är borta"
    trigger:
      - platform: state
        entity_id: group.family
        to: "not_home"
        for:
          minutes: 15
    action:
      - service: climate.set_temperature
        target:
          entity_id: climate.heat_pump_curve
        data:
          temperature: 18
      - service: persistent_notification.create
        data:
          title: "🏠 Energisparläge"
          message: "Värmepumpen sänkt till 18°C (ingen hemma)"

  - alias: "Heat Pump - Welcome Home"
    trigger:
      - platform: state
        entity_id: group.family
        to: "home"
    action:
      - service: climate.set_temperature
        target:
          entity_id: climate.heat_pump_curve
        data:
          temperature: 21
      - service: persistent_notification.create
        data:
          title: "🏡 Värmning aktiverad"
          message: "Måltemperatur åter till 21°C"
```

---

### **Automation 4: Effektivitetsöversikt via Log**

```yaml
automation:
  - alias: "Heat Pump - Efficiency Report"
    description: "Daglig rapport om värmepumpens effektivitet"
    trigger:
      - platform: time
        at: "20:00:00"
    action:
      - service: logbook.log
        data:
          name: "Heat Pump Daily Report"
          message: >
            🔥 Värmepump Dagsrapport
            Utetemp: {{ state_attr('climate.heat_pump_curve', 'outdoor_temperature') }}°C
            Innetelp: {{ state_attr('climate.heat_pump_curve', 'current_temperature') }}°C
            Rekomm. tillopptemp: {{ state_attr('climate.heat_pump_curve', 'recommended_supply_temp') }}°C
            COP: {{ state_attr('climate.heat_pump_curve', 'current_cop') }}
            Läge: {{ state_attr('climate.heat_pump_curve', 'optimization_mode') }}
```

---

## 📊 Input Helpers (För Manuell Styrning)

Skapa dessa helpers för manuel kontroll vid sidan av autostyrningen:

```yaml
# configuration.yaml
input_number:
  heat_pump_manual_offset:
    name: "Manual Heat Pump Offset"
    description: "Manuel justering av värmekurva"
    min: -10
    max: 10
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:thermometer-plus
  
  heat_pump_comfort_factor:
    name: "Heat Pump Comfort Factor"
    description: "Justera mellan effektivitet och komfort"
    min: 0
    max: 100
    step: 5
    unit_of_measurement: "%"
    icon: mdi:sofa
  
  heat_pump_min_temp:
    name: "Heat Pump Min Temperature"
    min: 15
    max: 25
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:thermometer-low
  
  heat_pump_max_temp:
    name: "Heat Pump Max Temperature"
    min: 20
    max: 30
    step: 0.5
    unit_of_measurement: "°C"
    icon: mdi:thermometer-high

input_select:
  heat_pump_mode:
    name: "Heat Pump Mode"
    description: "Välj optimeringsläge"
    options:
      - comfort
      - efficiency
      - balanced
    icon: mdi:cog
```

---

## 🎨 Dashboard Visualisering

Exempel på Lovelace-dashboard för övervakning:

```yaml
# dashboard.yaml (via UI Editor)
views:
  - title: "Heat Pump"
    cards:
      - type: thermostat
        entity: climate.heat_pump_curve
        
      - type: entities
        title: "Temperature Status"
        entities:
          - entity: sensor.outdoor_temperature
            name: "Outdoor"
          - entity: sensor.living_room_temp
            name: "Living Room"
          - entity: sensor.bedroom_temp
            name: "Bedroom"
          - entity: sensor.kitchen_temp
            name: "Kitchen"
      
      - type: gauge
        title: "Recommended Supply Temp"
        entity: sensor.heat_pump_supply_setpoint
        min: 30
        max: 70
        unit: "°C"
      
      - type: entities
        title: "Controls"
        entities:
          - entity: input_number.heat_pump_manual_offset
          - entity: input_select.heat_pump_mode
          - entity: input_number.heat_pump_min_temp
          - entity: input_number.heat_pump_max_temp
      
      - type: history-stats
        title: "COP Today"
        entities:
          - sensor.heat_pump_current_cop
        period: day
```

---

## 🔗 Integration med andra Automations

### **Kombinera med Spotpriser**

```yaml
automation:
  - alias: "Heat Pump - Spot Price Optimization"
    description: "Öka värmning när strömmen är billig"
    trigger:
      - platform: numeric_state
        entity_id: sensor.spot_price
        below: 0.5  # Under 50 öre/kWh
    action:
      - service: number.set_value
        target:
          entity_id: number.heat_pump_supply_setpoint
        data:
          value: "{{ (state_attr('climate.heat_pump_curve', 'recommended_supply_temp') | float(0)) + 2 }}"
```

### **Väderintegration (Prognos)**

```yaml
automation:
  - alias: "Heat Pump - Weather Forecast"
    description: "Justera för förutspådd temperaturändring"
    trigger:
      - platform: time_pattern
        hours: "*/3"
    action:
      - service: persistent_notification.create
        data:
          title: "Väder-baserad Värmejustering"
          message: "Prog. utetemp: {{ state_attr('weather.forecast', 'forecast')[0]['temperature'] }}°C"
```

---

## 📱 Notifikationer

```yaml
# configuration.yaml
automation:
  - alias: "Heat Pump - Anomaly Notification"
    description: "Varna vid ovanligt hög energiförbrukning"
    trigger:
      - platform: numeric_state
        entity_id: sensor.heat_pump_power_input
        above: 10  # 10kW
    action:
      - service: notify.mobile_app_iphone
        data:
          title: "⚠️ Värmepump Varning"
          message: "Höga strömförbrukning: {{ states('sensor.heat_pump_power_input') }} kW"
      - service: logbook.log
        data:
          name: "Heat Pump Alert"
          message: "Anomal högel strömförbrukning"
```

---

## 🧪 Test & Debug Automations

För felsökning:

```yaml
automation:
  - alias: "Heat Pump - Debug: State Changes"
    trigger:
      - platform: state
        entity_id: 
          - climate.heat_pump_curve
          - sensor.outdoor_temperature
          - sensor.living_room_temp
    action:
      - service: system_log.write
        data:
          level: info
          logger: heat_pump
          message: "State changed: {{ trigger.entity_id }} = {{ trigger.to_state.state }}"
```

---

**Tips:** Testa automations via Developer Tools → Automations → "Execute" innan de går live!

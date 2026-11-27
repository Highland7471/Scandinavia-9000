# QUICK START - Steg-för-steg Installation

## 📋 Steg 1: Förberedelse

### Vad behöver du?
- ✅ Home Assistant (2023.9+)
- ✅ Värmepump integrerad i Home Assistant
- ✅ Minst 1 (rekommenderat 3) rumstemperatursensor
- ✅ Utetemperatursensor (väder eller extern sensor)

### Hitta dina Entitets-ID

1. Öppna **Developer Tools → States**
2. Sök efter och kopiera:
   - `climate.*` ← Din värmepump
   - `sensor.*outdoor*` ← Utetemperatur
   - `sensor.*temp*` ← Rumstemperaturer
   - `number.*` ← Styrbar tillopptemperatur (valfritt)

**Exempel på vad du behöver kopiera:**
```
climate.scandinavia_9000
sensor.outdoor_temperature  
sensor.living_room_temp
sensor.bedroom_temp
sensor.kitchen_temp
number.heat_pump_supply_setpoint    ← Valfritt för autostyrning
```

---

## 🔧 Steg 2: Installera Integrationsfiler

### A. Via SAMBA/SMB (Rekommenderat)
1. Öppna File Editor i Home Assistant
2. Navigera till `custom_components/`
3. Skapa ny mapp: `heat_pump_curve_optimizer`
4. Kopiera dessa **7 filer** dit:
   - `__init__.py`
   - `manifest.json`
   - `config_flow.py`
   - `climate.py`
   - `number.py`
   - `sensor.py`
   - `curve_optimizer.py`
   - `const.py`

### B. Via Terminal (Advanced)
```bash
cd /config/custom_components
mkdir -p heat_pump_curve_optimizer
# Kopiera filerna här
```

---

## 🔄 Steg 3: Starta Om Home Assistant

```
Settings → System → Restart Home Assistant
```

Vänta tills den startar om (2-5 minuter).

---

## ⚙️ Steg 4: Lägg Till Integrationen

### Via GUI (Rekommenderat)

1. **Settings → Devices & Services → Integrations**
2. **Klick: "Create Integration"** (blå knapp nere till höger)
3. Sök: **"Heat Pump"**
4. Klick: **"Heat Pump Curve Optimizer"**

### Följ de 4 Stegen

#### **Steg 1/4: Grundkonfiguration**
```
Namn:                "Heat Pump Curve"
Värmepump:           climate.scandinavia_9000
Utetemperatur:       sensor.outdoor_temperature
Måltemperatur:       21 °C

Klick: NEXT
```

#### **Steg 2/4: Rumsgivare**
```
Rumstemperaturer: [Välj flera med Ctrl+Click]
  ✓ sensor.living_room_temp
  ✓ sensor.bedroom_temp
  ✓ sensor.kitchen_temp

Rumsnamn (valfritt):
  "Living Room, Bedroom, Kitchen"

Klick: NEXT
```

#### **Steg 3/4: Styrentiteter**
```
Entiteter att styra: [Välj valfritt]
  ☐ number.heat_pump_supply_setpoint
  ☐ number.heat_pump_curve_offset

Aktivera autostyrning: [Toggle ON/OFF]
  - ON = Automatisk styrning
  - OFF = Bara rekommendationer

Klick: NEXT
```

#### **Steg 4/4: Avancerat**
```
Min tillopptemperatur:    30 °C
Max tillopptemperatur:    70 °C
Optimeringsläge:          Balanced
Uppdateringsintervall:    300 sekunder

Klick: CREATE
```

---

## ✅ Steg 5: Verifiera Installation

### A. Kontrollera Climate Entity
1. **Developer Tools → States**
2. Sök: `climate.heat_pump_curve`
3. Du bör se:
   ```
   current_temperature: 21.5
   target_temperature: 21.0
   
   Attributes:
   - outdoor_temperature: 5.3
   - room_temperatures: {Living Room: 21.2, ...}
   - recommended_supply_temp: 48.5
   - current_cop: 4.2
   ```

### B. Kontrollera Sensorer
Sök efter:
- `sensor.heat_pump_recommended_supply_temp` ← Rekommendation
- `sensor.heat_pump_heating_demand` ← Värmebehov
- `sensor.heat_pump_curve_offset` ← Offset

### C. Se på Dashboard
1. **Klick: Heat Pump Curve** i Integrations-listan
2. Du bör se ett **Thermostat-kort**
3. Klick på det för att se alla attribut

---

## 🎮 Steg 6: Första Testet

### Manual Styrning (Rekommenderat första)
```
1. Gå till: Climate entity
2. Högerklick → "Edit"
3. Ändra måltemperatur från 21 → 22°C
4. Vänta 30 sekunder
5. Kolla: recommended_supply_temp bör öka!
```

### Auto-Styrning (Senare, när du är säker)
```
1. Redigera Integration
2. Steg 3: Aktivera autostyrning ON
3. Välja styrentiteter
4. Spara
5. Värmepumpen justeras automatiskt
```

---

## 📱 Steg 7: Lägg Till på Dashboard (Valfritt)

### Via Lovelace UI

```yaml
# Skapa ett nytt kort:
- type: climate
  entity: climate.heat_pump_curve

# Eller mer avancerat:
- type: custom:thermostat
  entity: climate.heat_pump_curve
  attributes:
    - outdoor_temperature
    - recommended_supply_temp
    - current_cop
```

### Eller Manuell YAML

1. Settings → Dashboards → Skapa ny
2. Edit UI
3. Paste denna YAML:

```yaml
views:
  - title: Heat Pump
    cards:
      - type: thermostat
        entity: climate.heat_pump_curve
      
      - type: entities
        entities:
          - entity: sensor.outdoor_temperature
          - entity: sensor.living_room_temp
          - entity: sensor.heat_pump_recommended_supply_temp
```

---

## 🐛 Felsökning på Vägen

| Fel | Lösning |
|-----|---------|
| "Entitet hittades inte" | Kopiera rätt entity_id från States |
| "Kan inte välja climate" | Värmepumpen kanske heter något annat, sök i States |
| "Ingen data uppdateras" | Vänta 5+ minuter, check uppdateringsintervall |
| "Integrationern startar inte" | Se Home Assistant Logs (Settings → System → Logs) |

---

## ✨ Det var allt!

Du har nu:
- ✅ Värmepumpscurva som justeras automatiskt
- ✅ Rekommendationer för optimal temperatur
- ✅ Effektivitetsöversikt via COP
- ✅ Möjlighet till autostyrning

### Nästa steg:
- 🤖 [Lägg till automations](./AUTOMATION_EXAMPLES.md)
- 📊 [Skapa dashboard](./README.md#-dashboard-visualisering)
- ⚙️ [Fine-tune inställningar](./CONFIGURATION_GUIDE.md)

---

**Frågor?** Kolla:
- 📖 [Konfigurationsguiden](./CONFIGURATION_GUIDE.md)
- 🤖 [Automationsexempel](./AUTOMATION_EXAMPLES.md)
- 📚 [Home Assistant Docs](https://www.home-assistant.io/docs/)

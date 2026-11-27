# 📦 Installation & Användning - Sammanfattning

## ✅ Vad du har fått

Du har nu en **komplett Home Assistant-integration** för värmepumpkurvoptimering med:

### 🔧 Core Files (7 st)
- `__init__.py` - Integration setup
- `manifest.json` - Metdata
- `config_flow.py` - 4-steg GUI-konfiguration
- `climate.py` - Huvudentity med styrning
- `number.py` - Justeringskontroller
- `sensor.py` - Övervakningssensorer  
- `curve_optimizer.py` - Kurvberäkningsmotorn
- `const.py` - Konstanter

### 📚 Dokumentation (5 guider)
1. **README.md** - Översikt och funktioner
2. **QUICKSTART.md** ⭐ - Steg-för-steg installation
3. **CONFIGURATION_GUIDE.md** - Detaljerad konfigurering
4. **AUTOMATION_EXAMPLES.md** - Praktiska templates
5. **YAML_CONFIGURATION.md** - Manual YAML-setup

---

## 🚀 Två Vägar In

### **Väg 1: GUI-baserad (Rekommenderat för nybörjare)**

```
1. Kopiera filerna till custom_components/heat_pump_curve_optimizer/
2. Starta om Home Assistant
3. Settings → Integrations → Create
4. Sök "Heat Pump Curve Optimizer"
5. Följ 4-stegs GUI
```

👉 **[Detaljerad guide: QUICKSTART.md](./QUICKSTART.md)**

---

### **Väg 2: YAML-baserad (För avancerade)**

```
1. Kopiera filerna (samma som ovan)
2. Skapa packages/heat_pump.yaml
3. Paste YAML från YAML_CONFIGURATION.md
4. Starta om Home Assistant
```

👉 **[YAML-mall: YAML_CONFIGURATION.md](./YAML_CONFIGURATION.md)**

---

## 🎯 Installation i 5 Minuter

### Steg 1: Hitta dina Entitets-ID
```
Developer Tools → States → Kopiera:
- climate.*heat*pump*
- sensor.*outdoor*temp*
- sensor.*room*temp* (3+ st)
- number.*supply* (valfritt)
```

### Steg 2: Kopiera Filerna
```
custom_components/heat_pump_curve_optimizer/
├── __init__.py
├── manifest.json
├── config_flow.py
├── climate.py
├── number.py
├── sensor.py
├── curve_optimizer.py
└── const.py
```

### Steg 3: Starta Om
```
Settings → System → Restart Home Assistant
Vänta 2-5 minuter
```

### Steg 4: Skapa Integrationen
```
Settings → Integrations → Create Integration
Sök: "Heat Pump Curve Optimizer"
Följ 4 steg:
  1. Värmepump + Utetemp
  2. Rumsgivare
  3. Styrentiteter
  4. Avancerat
```

### Steg 5: Se Resultat
```
Developer Tools → States → Sök "heat_pump_curve"
Du bör se:
- current_temperature
- recommended_supply_temp
- current_cop
- heating_demand
```

---

## 🎮 Två Styrlägen

### **Läge A: Rekommendation (Rekommenderat första)**
```yaml
Steg 3: Styrentiteter = [Tomt/Lämna tom]
Autostyrning = OFF

Du får bara rekommendationer, styr manuellt.
Säkrare för testning!
```

### **Läge B: Autostyrning (Senare när säker)**
```yaml
Steg 3: Styrentiteter = [Välj number-entiteter]
Autostyrning = ON

Värmepumpen justeras automatiskt.
```

---

## 📊 Hur Det Fungerar

```
┌─────────────────────────────────────────┐
│   Input Data från Home Assistant        │
├─────────────────────────────────────────┤
│ • Rumstemperaturer (3 sensorer)         │
│ • Utetemperatur                         │
│ • Värmepumpens COP                      │
│ • Måltemperatur (21°C)                  │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│   Kurvberäkningsmotorn                  │
├─────────────────────────────────────────┤
│ Base Curve (från grundkurva)            │
│ + Comfort Adjustment (temperatur)       │
│ + COP Adjustment (effektivitet)         │
│ + Demand Adjustment (värmebehov)        │
│ = Final Supply Temperature              │
└──────────────┬──────────────────────────┘
               │
               ▼
┌─────────────────────────────────────────┐
│   Output: Rekommendation eller Styrning │
├─────────────────────────────────────────┤
│ ✓ Climate Entity attribut               │
│ ✓ Sensor: recommended_supply_temp       │
│ ✓ [AUTO] Skicka till värmepump          │
└─────────────────────────────────────────┘
```

---

## 🎨 Integration med Home Assistant

### **Climate Entity**
```
climate.heat_pump_curve
├── Attribut: outdoor_temperature
├── Attribut: room_temperatures
├── Attribut: recommended_supply_temp
├── Attribut: current_cop
└── Attribut: optimization_mode
```

### **Number Controls**
```
number.heat_pump_comfort_factor       (-5 till +5)
number.heat_pump_efficiency_factor    (-5 till +5)
number.heat_pump_cop_target           (2 till 6)
```

### **Sensors**
```
sensor.heat_pump_recommended_supply_temp
sensor.heat_pump_heating_demand
sensor.heat_pump_curve_offset
```

---

## 🤖 Automations (Exempel)

### **Nattläge**
```yaml
- alias: "Night Mode"
  trigger: { platform: time, at: "22:00" }
  action:
    - service: climate.set_temperature
      target: { entity_id: climate.heat_pump_curve }
      data: { temperature: 19 }
```

### **Kallväderboost**
```yaml
- alias: "Cold Weather"
  trigger:
    - platform: numeric_state
      entity_id: sensor.outdoor_temp
      below: -15
  action:
    - service: number.set_value
      target: { entity_id: number.comfort_factor }
      data: { value: 2 }
```

👉 **[Fler automationsexempel: AUTOMATION_EXAMPLES.md](./AUTOMATION_EXAMPLES.md)**

---

## 🐛 Vanliga Problem & Lösningar

| Problem | Lösning |
|---------|---------|
| "Entitet hittades inte" | Kontrollera entity_id i Developer Tools → States |
| "Ingen uppdatering" | Vänta 5+ minuter, verifiera sensordatakvalitet |
| "COP visar inte" | Värmepumpen kanske saknar COP-attribut |
| "Styrning fungerar inte" | Kontrollera autostyrning är ON, number-entitet korrekt |
| "Integrationern startar inte" | Se Home Assistant Logs |

---

## 📚 Dokumentation Mapp

```
📄 README.md                    ← Oversikt
📄 QUICKSTART.md               ← BÖRJA HÄR! (5 min installation)
📄 CONFIGURATION_GUIDE.md      ← Detaljerad setup
📄 AUTOMATION_EXAMPLES.md      ← Praktiska templates
📄 YAML_CONFIGURATION.md       ← Manual YAML-baserad
📄 INSTALLATION_GUIDE.md       ← Denna fil
```

**Rekommenderad läsordning:**
1. ⭐ QUICKSTART.md (installation)
2. CONFIGURATION_GUIDE.md (hur välja entiteter)
3. AUTOMATION_EXAMPLES.md (optional, för automations)

---

## ✨ Next Steps

### Efter Installation:

1. **Testa manuellt först**
   - Ändra måltemperatur i Climate entityn
   - Se rekommenderad tillopptemperatur ändras
   - Verifiera i Developer Tools

2. **Lägg till Dashboard** (valfritt)
   - Skapa kort för temperaturöversikt
   - Lägg till justeringskontroller

3. **Lägg till Automations** (senare)
   - Nattläge
   - Kallväderboost
   - Hemstatus integration

4. **Fine-tune Inställningar**
   - Justera Comfort Factor
   - Ändra Optimization Mode
   - Justera Update Interval

---

## 🎓 Lär dig Mer

### Integration Concepts
- **Climate Entity** - Värmepumpens main interface
- **Number Entity** - Styrbar parameter
- **Sensor Entity** - Skrivskyddad information
- **State Attributes** - Extra data på entityn

### Home Assistant
- Developer Tools → States (hitta entiteter)
- Developer Tools → Services (testa services)
- Developer Tools → Automations (testa automations)
- Logs (felsökning)

---

## 🔄 Uppdateringar & Support

### Versionshistorik
- **v1.0.0** (2024-11-27) - Initial release

### Framtida Features
- [ ] Machine Learning-prognos
- [ ] Väderprognos-integration
- [ ] Spotpris-optimering
- [ ] Multi-zone support
- [ ] REST API

---

## 📝 Notering

**Viktigt att veta:**
- Integrationen läser data, styr INTE värmepumpen utan ditt godkännande
- Alltid möjligt att stänga av autostyrning
- Du kontrollerar alltid måltemperatur manuellt
- Rekommendationer visas i Climaten entitys attribut

**Testläge:**
- Börja med Rekommendationsläge (OFF autostyrning)
- Verifiera rekommendationer stämmer
- Aktivera autostyrning senare när säker

---

## 🆘 Behöver du hjälp?

1. **Läs dokumentationen** (länkad ovan)
2. **Kontrollera Logs:** Settings → System → Logs
3. **Developer Tools:** Verifiera entitets-ID:er
4. **Testa manuellt först** innan autostyrning

---

**Är du redo att börja?** 👉 [Öppna QUICKSTART.md](./QUICKSTART.md)

Lycka till! 🚀

# 🏠 Heat Pump Curve Optimizer - Komplett Paket

**En intelligent Home Assistant-integration för värmepumpkurvoptimering**

---

## 📦 Vad du har

### ✅ 8 Integrationsfiler (Ready to Install)
```
custom_components/heat_pump_curve_optimizer/
├── __init__.py                 # Setup och config
├── manifest.json               # Integration metadata
├── config_flow.py              # 4-steg GUI wizard
├── climate.py                  # Huvudentity
├── number.py                   # Justeringskontroller
├── sensor.py                   # Övervakningssensorer
├── curve_optimizer.py          # Kurvberäkningsmotorn
└── const.py                    # Konstanter
```

### 📚 6 Dokumentationsfiler (Guider & Manualer)
```
📄 INDEX.md                     ← Du läser detta nu
📄 QUICKSTART.md               ⭐ BÖRJA HÄR (5 min)
📄 INSTALLATION_GUIDE.md       📋 Detaljerad installation
📄 CONFIGURATION_GUIDE.md      🔧 Välja entiteter & inställningar
📄 AUTOMATION_EXAMPLES.md      🤖 Praktiska automationsmallar
📄 YAML_CONFIGURATION.md       🎯 Manual YAML-baserad setup
```

---

## 🚀 Snabbstart (5 Minuter)

### För Nybörjare:
1. **Kopiera** de 8 integrationsfilen till `custom_components/`
2. **Starta om** Home Assistant
3. **Öppna:** Settings → Integrations → Create
4. **Sök:** "Heat Pump Curve Optimizer"
5. **Följ** 4-steg guiden och välj dina sensorer/entiteter

👉 **[Detaljerad steg-för-steg guide →](./QUICKSTART.md)**

---

## 🎯 Två Vägar In

### **Väg A: GUI-Baserad (Rekommenderat)**
```
✅ Enklast för nybörjare
✅ Point-and-click interface
✅ Validering inbyggd
✅ Rekommenderat FÖRSTA gång

Följ: QUICKSTART.md → CONFIGURATION_GUIDE.md
```

### **Väg B: YAML-Baserad (Advanced)**
```
✅ Full kontroll
✅ Script-vänlig
✅ Perfekt för automatisering
✅ För erfarna HA-användare

Följ: YAML_CONFIGURATION.md
```

---

## 📚 Dokumentation - Vilken Guide?

| Situation | Öppna Denna |
|-----------|------------|
| "Jag är helt ny, visa mig allt" | [QUICKSTART.md](./QUICKSTART.md) ⭐ |
| "Hur installerar jag?" | [INSTALLATION_GUIDE.md](./INSTALLATION_GUIDE.md) |
| "Vilka entiteter ska jag välja?" | [CONFIGURATION_GUIDE.md](./CONFIGURATION_GUIDE.md) |
| "Hur lägger jag till automations?" | [AUTOMATION_EXAMPLES.md](./AUTOMATION_EXAMPLES.md) |
| "Jag vill skriva YAML direkt" | [YAML_CONFIGURATION.md](./YAML_CONFIGURATION.md) |
| "Vad gör integrationern?" | [README.md](./README.md) |

---

## 🎮 3-Steg Arbetsflöde

### Steg 1: Installera
```
Kopiera filer → Starta om → Skapa integration
(Se QUICKSTART.md)
```

### Steg 2: Konfigurera
```
Välja värmepump, sensorer, styrentiteter
Följ 4-steg guiden
(Se CONFIGURATION_GUIDE.md)
```

### Steg 3: Använd
```
Testläge: Se rekommendationer
Autostyrning: Värmepump justeras automatiskt
(Se AUTOMATION_EXAMPLES.md för tips)
```

---

## ✨ Vad den Gör

```
📊 Input: Rumstemperaturer + Utetemperatur + COP
         ↓
⚙️ Beräkning: Optimal värmepumpcurva
         ↓
📤 Output: Rekommendation eller Autostyrning
         ↓
🔥 Resultat: Perfekt värmkomfort & effektivitet
```

### Konkret Exempel

**Scenario:** Kall mornon (-5°C utomhus)
- Rumstemperatur är 20°C (måltemperatur 21°C)
- Värmepumpen har god effektivitet (COP 4.5)
- **Resultat:** Rekommendation "Tillopptemperatur 51°C"

**Om du aktiverar autostyrning:**
- Värmepumpen justeras automatiskt till 51°C
- Ingen manuell justering behövs

---

## 🎨 Två Styrlägen

### **Läge 1: Rekommendation (Testläge)**
- ✅ Säkraste för nya användare
- ✅ Se rekommendationer utan att styra
- ✅ Perfekt för verifiering
- Manuell styrning krävs

### **Läge 2: Autostyrning (Automatisk)**
- ✅ Värmepumpen justeras automatiskt
- ✅ Sparar energi & pengar
- ⚠️ Testa först med Läge 1
- Kan stängas av när helst

**Rekommendation:** Börja med Läge 1, byt till Läge 2 när du är säker.

---

## 🏗️ Integration Arkitektur

```
┌──────────────────────────────────────────────┐
│   Climate Entity: climate.heat_pump_curve    │
├──────────────────────────────────────────────┤
│ Attribut:                                    │
│ - outdoor_temperature: 5.3°C                 │
│ - room_temperatures: {...}                   │
│ - recommended_supply_temp: 51.5°C ⭐         │
│ - current_cop: 4.2                           │
│ - optimization_mode: balanced                │
└──────────────┬───────────────────────────────┘
               │
      ┌────────┴────────┐
      ▼                 ▼
┌───────────────┐  ┌──────────────┐
│ Number Entity │  │   Sensors    │
├───────────────┤  ├──────────────┤
│ comfort_      │  │ supply_temp  │
│ factor        │  │ heating_     │
│               │  │ demand       │
│ cop_target    │  │ curve_offset │
└───────────────┘  └──────────────┘
      │
      ▼ (Auto-styrning aktiverad)
┌──────────────────────────┐
│ Värmepumpens entiteter   │
│ (number.supply_setpoint) │
└──────────────────────────┘
```

---

## 🔧 Praktiska Examples

### Exempel 1: Nibe F1245
```
Värmepump:  climate.nibe_f1245
Utetemp:    sensor.nibe_outdoor_temp
Rumsgivare: sensor.nibe_room_1 → Living Room
            sensor.nibe_room_2 → Bedroom
            sensor.nibe_room_3 → Kitchen
Styrning:   number.nibe_supply_setpoint
```

### Exempel 2: Enkel Setup med Väderdata
```
Värmepump:  climate.heat_pump
Utetemp:    sensor.weather_temperature
Rumsgivare: Dina Zigbee/WiFi sensorer
Styrning:   Input number helpers
```

---

## 🤖 Automations (Exempel)

### Nattläge
```yaml
- trigger: { platform: time, at: "22:00" }
  action:
    service: climate.set_temperature
    target: { entity_id: climate.heat_pump_curve }
    data: { temperature: 19 }
```

### Kallväderboost
```yaml
- trigger:
    - platform: numeric_state
      entity_id: sensor.outdoor_temp
      below: -15
  action:
    service: number.set_value
    target: { entity_id: number.comfort_factor }
    data: { value: 3 }
```

👉 **[Fler automationsexempel →](./AUTOMATION_EXAMPLES.md)**

---

## ❓ FAQ

### **F: Behöver jag Nibe?**
S: Nej! Fungerar med alla värmepumpar med Home Assistant-integration.

### **F: Hur många rumsgivare behövs?**
S: Minst 1, optimalt 3-5. Fler ger bättre precision.

### **F: Kan det förstöra min värmepump?**
S: Nej. Du styr alltid. Börja med Rekommendationsläge.

### **F: Sparar det energi?**
S: Ja! Genom optimal temperaturstyrning. Tipiskt 10-15% besparingar.

### **F: Hur ofta uppdateras den?**
S: Varje 5 minuter (konfigurerbar, 60 sek - 1 timme).

---

## 🔍 Felsökning Snabbt

| Fel | Åtgärd |
|-----|--------|
| Integrationern syns inte | Kopiera filer, starta om HA |
| "Entitet hittades inte" | Kolla entity_id i States |
| Ingen uppdatering | Vänta 5 min, verifiera sensorer |
| Styrning fungerar inte | Aktivera autostyrning, kontrollera entitet |

👉 **[Detaljerad felsökning →](./CONFIGURATION_GUIDE.md#-felsökning)**

---

## 📈 Tippseck: Hur Optimera

1. **Börja med Balanced Mode** - Bäst för de flesta
2. **Justera Comfort Factor** - Högre = varmare
3. **Testa en vecka** - Se effekten
4. **Fine-tune inställningar** - Baserat på resultat
5. **Lägg till automations** - Nattläge, hemstatus osv.

---

## 🎓 Lär dig Mer

### Home Assistant Basics
- **Developer Tools → States** - Hitta entiteter
- **Developer Tools → Services** - Testa services
- **Developer Tools → Automations** - Testa automations
- **Settings → System → Logs** - Felsökning

### Integration Concepts
- **Climate Entity** - Värmepump interface
- **Number Entity** - Styrbar parameter
- **Sensor Entity** - Skrivskyddad data
- **State Attributes** - Extra info

---

## 📞 Support & Feedback

### Om något inte fungerar:
1. Läs relevanta guider (se ovan)
2. Kontrollera Logs i Home Assistant
3. Verifiera entity_id:er i Developer Tools
4. Testa manuell styrning först

### Idéer för förbättringar?
- Öppna issue på GitHub
- Föreslå nya features
- Dela dina användarfall

---

## 🗂️ Filöversikt

```
📄 INDEX.md                      ← Du läser detta
📄 README.md                     ← Teknisk överblick
📄 QUICKSTART.md                ⭐ START HÄR (5 min)
📄 INSTALLATION_GUIDE.md        📋 Installation detaljerat
📄 CONFIGURATION_GUIDE.md       🔧 Välja entiteter
📄 AUTOMATION_EXAMPLES.md       🤖 Automations
📄 YAML_CONFIGURATION.md        🎯 Manual YAML

📂 integration/
├── __init__.py
├── manifest.json
├── config_flow.py
├── climate.py
├── number.py
├── sensor.py
├── curve_optimizer.py
└── const.py
```

---

## 🎯 Rekommenderad Väg

```
1. Läs denna INDEX.md ✓ (Du är här)
   │
2. Öppna QUICKSTART.md ⭐
   │ (Installation 5 min)
   │
3. Öppna CONFIGURATION_GUIDE.md 🔧
   │ (Välja entiteter)
   │
4. Testa Rekommendationsläge 🧪
   │ (Se rekommendationer)
   │
5. [VALFRITT] Lägg till Automations 🤖
   │ (Se AUTOMATION_EXAMPLES.md)
   │
6. [VALFRITT] Aktivera Autostyrning 🔥
   │ (Värmepumpen justeras automatiskt)
   │
✅ Klar!
```

---

## 🚀 Kom igång Nu!

**Nästa steg:** 👉 [Öppna QUICKSTART.md](./QUICKSTART.md)

Det tar bara 5 minuter att installera!

---

**Version:** 1.0.0  
**Senast uppdaterad:** 2024-11-27  
**Utvecklare:** @Highland7471  
**Licens:** MIT

Lycka till! 🎉

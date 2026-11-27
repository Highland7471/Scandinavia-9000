# 🎨 Visual Guide - Hur Det Fungerar

## 🔄 Dataflödet

```
HOME ASSISTANT
│
├─────────────────────────────────────────────────────────┐
│                                                         │
│  📊 INPUT DATA                                          │
│  ├─ sensor.outdoor_temperature        → 5.3°C          │
│  ├─ sensor.living_room_temp           → 21.2°C         │
│  ├─ sensor.bedroom_temp               → 20.8°C         │
│  ├─ sensor.kitchen_temp               → 21.5°C         │
│  ├─ climate.heat_pump (COP)           → 4.2            │
│  └─ Måltemperatur (inställning)       → 21°C           │
│                                                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  🧮 BERÄKNINGAR (curve_optimizer.py)                    │
│                                                         │
│  Steg 1: Base Curve Lookup                              │
│  ├─ Utetemp: 5.3°C                                      │
│  └─ → Base Supply: 45.2°C (interpolerad från tabell)    │
│                                                         │
│  Steg 2: Comfort Adjustment                             │
│  ├─ Medel rumstemperatur: 21.2°C                        │
│  ├─ Måltemperatur: 21°C                                 │
│  ├─ Avvikelse: +0.2°C                                   │
│  └─ Justering: +0.2 × 3 = +0.6°C                        │
│                                                         │
│  Steg 3: COP Adjustment                                 │
│  ├─ Nuvarande COP: 4.2                                  │
│  ├─ Target COP: 4-5 (balanced)                          │
│  └─ Justering: 0°C (redan optimal)                      │
│                                                         │
│  Steg 4: Heating Demand Adjustment                      │
│  ├─ Värmebehov: 50% (balanserat)                        │
│  └─ Justering: (0.5 - 0.5) × 10 = 0°C                   │
│                                                         │
│  🎯 FINAL BERÄKNING:                                    │
│  45.2 + 0.6 + 0 + 0 = 45.8°C                            │
│                                                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  📤 OUTPUT                                              │
│  ├─ climate.heat_pump_curve                             │
│  │  └─ recommended_supply_temp: 45.8°C  ⭐             │
│  ├─ sensor.heat_pump_recommended_supply_temp: 45.8°C   │
│  ├─ sensor.heat_pump_heating_demand: 50%              │
│  └─ number.comfort_factor: 0 (kan justeras)             │
│                                                         │
└─────────────────────────────────────────────────────────┘
         ↓
    ┌────────────────────────┐
    │ Autostyrning Aktiverad? │
    └──────┬────────────┬─────┘
           │            │
       JA  │            │ NEJ
           │            │
           ▼            ▼
      ┌─────────┐   ┌──────────┐
      │  PUSH   │   │   VISA   │
      │   TIL   │   │   BARA   │
      │VÄRMEPUMP│   │   TIPS   │
      └────┬────┘   └──────────┘
           │
           ▼
    ┌────────────────────────┐
    │ number.supply_setpoint │
    │ Ändras till 45.8°C     │
    └────────────────────────┘
           │
           ▼
    ┌────────────────────────┐
    │  VÄRMEPUMP JUSTERAR    │
    │  TILLOPPTEMPERATUR     │
    │  Automatiskt!          │
    └────────────────────────┘
```

---

## 🎮 Två Styrlägen - Visuellt

### **Läge 1: Rekommendation (Testläge)**

```
┌──────────────────────────────────────────┐
│   Autostyrning: OFF                      │
└──────────────────────────────────────────┘
         │
         ▼
   Beräkna optimal
   tillopptemperatur
         │
         ▼
   📊 Visa i Climate Entity
   recommended_supply_temp = 45.8°C
         │
         ▼
   👤 Användare kan läsa
   och justera manuellt
         │
         ▼
   ⚠️ INGEN automatisk styrning
   till värmepumpen
         │
   ✅ Säkert för testning!
```

### **Läge 2: Autostyrning (Automatisk)**

```
┌──────────────────────────────────────────┐
│   Autostyrning: ON                       │
│   Styrentitet vald: number.supply_set... │
└──────────────────────────────────────────┘
         │
         ▼
   Beräkna optimal
   tillopptemperatur
         │
         ▼
   📊 Visa i Climate Entity
   recommended_supply_temp = 45.8°C
         │
         ▼
   🔥 PUSH till värmepump
   number.supply_setpoint = 45.8
         │
         ▼
   ⚙️ VÄRMEPUMPEN JUSTERAS
   AUTOMATISKT
         │
   ✅ 100% automatisk drift!
   ⚠️ Kan stängas av när helst
```

---

## 📊 Configuration Wizard (GUI)

```
START
  │
  ▼
┌─────────────────────────────────────┐
│ STEG 1: Grundkonfiguration          │
│ ├─ Värmepump: climate.xxx           │
│ ├─ Utetemp: sensor.outdoor_temp    │
│ └─ Måltemperatur: 21°C              │
└──────────┬──────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│ STEG 2: Rumsgivare                  │
│ ├─ Sensor 1: Living Room            │
│ ├─ Sensor 2: Bedroom                │
│ └─ Sensor 3: Kitchen                │
└──────────┬──────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│ STEG 3: Styrentiteter               │
│ ├─ Entitet: number.supply_setpoint  │
│ └─ Autostyrning: ON/OFF             │
└──────────┬──────────────────────────┘
           │
           ▼
┌─────────────────────────────────────┐
│ STEG 4: Avancerat                   │
│ ├─ Min temp: 30°C                   │
│ ├─ Max temp: 70°C                   │
│ ├─ Mode: balanced                   │
│ └─ Intervall: 300 sec               │
└──────────┬──────────────────────────┘
           │
           ▼
       ✅ KLAR!
```

---

## 🌡️ Temperaturberäkning - Exempel

### Scenario 1: Normal vinterdag

```
INPUTS:
├─ Utetemp: -5°C
├─ Rumstemperaturer: [20.5°C, 21.0°C, 21.5°C]
├─ Medel: 21.0°C
├─ Måltemperatur: 21°C
└─ COP: 4.2

BERÄKNING:
├─ Base Curve (-5°C): 51°C
├─ Comfort Adj (0°C diff): 0°C
├─ COP Adj (4.2): 0°C
├─ Demand Adj (normal): 0°C
─────────────────────
RESULTAT: 51°C ✅
```

### Scenario 2: Kallt väder + lågt COP

```
INPUTS:
├─ Utetemp: -20°C
├─ Rumstemperaturer: [18.0°C, 18.5°C, 19.0°C]
├─ Medel: 18.5°C
├─ Måltemperatur: 21°C
└─ COP: 2.8 (låg!)

BERÄKNING:
├─ Base Curve (-20°C): 60°C
├─ Comfort Adj (-2.5°C): -2.5°C × 3 = +7.5°C
├─ COP Adj (2.8): +2°C (COP låg)
├─ Demand Adj (högt): +3°C
─────────────────────
RESULTAT: 72.5°C → Clamped 70°C ⚠️ Max!

🔴 Värmepumpen jobbar hårt
```

### Scenario 3: Varm dag + högt COP

```
INPUTS:
├─ Utetemp: 15°C
├─ Rumstemperaturer: [22.0°C, 22.5°C, 23.0°C]
├─ Medel: 22.5°C
├─ Måltemperatur: 21°C
└─ COP: 5.5 (högt!)

BERÄKNING:
├─ Base Curve (15°C): 40°C
├─ Comfort Adj (+1.5°C): +1.5°C × 3 = +4.5°C
├─ COP Adj (5.5): -2°C (COP högt, spara energi)
├─ Demand Adj (lågt): -2°C
─────────────────────
RESULTAT: 40.5°C

🟢 Effektiv drift, låg energiförbrukning
```

---

## 🎯 Optimization Modes Visuellt

```
┌────────────────────────────────────────────────────────┐
│                 OPTIMIZATION MODES                      │
├────────────────────────────────────────────────────────┤
│                                                        │
│  COMFORT                   BALANCED         EFFICIENCY │
│  🛋️ 100%                    ⚖️ 60/40         ⚡ 100%  │
│                                                        │
│  Prioriterar:            Kombination:      Prioriterar:
│  ├─ Stabil inomhus       ├─ 60% Effekt    ├─ Högt COP
│  ├─ Låga temp svingar    └─ 40% Komfort   ├─ Låg energi
│  └─ Snabb respons                          └─ Långsam
│                                               justering
│  Effekt:                 Effekt:            Effekt:
│  🔴 Högre energi          ✅ Bäst för       🟢 Lägre energi
│  🟢 Maxkomfort            flesta fall        ⚠️ Långsammare
│                                               justering
│
│  Används när:            Används när:       Används när:
│  ├─ Hemma hela dagen     ├─ Normal drift   ├─ Hemma hela
│  ├─ Känslig för kyla     └─ Okänd          │   dagen
│  └─ Max behag                              ├─ Villig att
│                                            │   acceptera
│                                            │   långsammare
│                                            │   justering
└────────────────────────────────────────────────────────┘
```

---

## 🔄 Update Cycle

```
Tid: 00:00     05:00     10:00     15:00     20:00
     │          │         │         │         │
     ▼          ▼         ▼         ▼         ▼
Uppdatering (var 5 min)
├─ Läs sensorer
├─ Beräkna kurva
├─ Uppdatera climate entity
└─ [AUTO] Push till värmepump

┌──────────────────────────────────┐
│ Update Cycle (default: 300 sec)  │
├──────────────────────────────────┤
│ 1. Läs outdoor_temp              │
│ 2. Läs room_temps                │
│ 3. Hämta COP från värmepump      │
│ 4. Beräkna optimal supply_temp   │
│ 5. Uppdatera climate entity      │
│ 6. [AUTO] Styr värmepump         │
│ 7. Vänta 300 sekunder            │
│ 8. Repetera från steg 1          │
└──────────────────────────────────┘

Intervall kan ändras:
├─ 60 sekunder  = Mycket reaktiv (högt CPU)
├─ 300 sekunder = Rekommenderat (default)
└─ 3600 sekunder = Väldigt långsam
```

---

## 📱 Entity Mapping

```
HOME ASSISTANT

climate.heat_pump_curve (MAIN ENTITY)
├─ Attributes:
│  ├─ outdoor_temperature: 5.3°C
│  ├─ room_temperatures: {Living: 21.2, Bed: 20.8, Kit: 21.5}
│  ├─ recommended_supply_temp: 45.8°C ⭐ VIKTIG
│  ├─ current_cop: 4.2
│  ├─ optimization_mode: balanced
│  ├─ control_entities: [number.supply_setpoint]
│  └─ auto_control_enabled: true/false
│
├─ State: heat
├─ Current Temp: 21.0°C (avg)
└─ Target Temp: 21°C (kan ändras)

number.comfort_factor
├─ Value: 0 (-5 till +5)
└─ Effekt: Justerar temperatur ±3°C per enhet

number.efficiency_factor
├─ Value: 0 (-5 till +5)
└─ Effekt: Prioriterar energieffektivitet

number.cop_target
├─ Value: 4 (2 till 6)
└─ Effekt: Target COP för optimering

sensor.heat_pump_recommended_supply_temp
├─ Value: 45.8 °C
└─ Unit: °C

sensor.heat_pump_heating_demand
├─ Value: 50 %
└─ Vad procenten betyder
```

---

## ✨ All-in-One Data Flow

```
                STEP 1: INPUT
                      │
         ┌────────────┼────────────┐
         │            │            │
      Outdoor      Rooms        Värmepump
       Temp         Temp         COP
         │            │            │
         └────────────┼────────────┘
                      │
                      ▼
                STEP 2: MATH
       ┌──────────────────────────┐
       │  Base + Comfort + COP +  │
       │  + Demand = Final Supply │
       └──────────┬───────────────┘
                  │
                  ▼
           STEP 3: OUTPUT
         ┌─────────────────────┐
         │  recommended_supply │
         │      _temp = 45.8   │
         └─────────┬───────────┘
                   │
         ┌─────────┴──────────┐
         │                    │
         ▼                    ▼
      Autostyrning       Rekommendation
         OFF?               (manuell)
         │                    │
         ▼                    ▼
      JA: PUSH          Visa i Climate
      till värmepump    Entity attribut
         │                    │
         ▼                    ▼
      Värmepumpen        Användare kan
      justerar auto.      läsa och justera
                           manuellt
```

---

**Denna guide hjälper dig förstå det interna flödet!**

För implementation: Se [QUICKSTART.md](./QUICKSTART.md) och [CONFIGURATION_GUIDE.md](./CONFIGURATION_GUIDE.md)

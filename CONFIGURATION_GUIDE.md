# Konfigurationsguide - Heat Pump Curve Optimizer

## 🎯 Steg 1-4: Konfigureringsflödet

Integrationen har ett **4-stegs GUI-flöde** som gör det enkelt att välja entiteter:

### **Steg 1: Grundkonfiguration**
```
Namn: Heat Pump Curve                    ← Vad vill du kalla integrationen?
Värmepump: climate.scandinavia_9000      ← Din värmepumpens climate-entitet
Utetemperatur: sensor.outdoor_temp       ← Väderdata eller utesensor
Måltemperatur: 21°C                      ← Önskad inomhustemperatur
```

### **Steg 2: Rumsgivare**
```
Rumstemperaturgivare: [Välj flera]
  ✓ sensor.living_room_temp
  ✓ sensor.bedroom_temp
  ✓ sensor.kitchen_temp

Rumsnamn (valfritt): Living Room, Bedroom, Kitchen
```
> **Tips:** Minst 1 sensor behövs, 3 rekommenderas för bättre precision

### **Steg 3: Styrentiteter**
```
Entiteter att styra: [Välj flera]
  ✓ number.heat_pump_supply_setpoint
  ✓ number.heat_pump_curve_offset

Aktivera autostyrning: ON
```
> **Exempel på styrbara entiteter:**
> - `number.*` - Direkta temperature setpoints
> - `climate.*` - Värmepumpens climate-entity
> - Custom integrations (IVT, Nibe, etc.)

### **Steg 4: Avancerade inställningar**
```
Min tillopptemperatur: 30°C
Max tillopptemperatur: 70°C
Optimeringsläge: Balanced
Uppdateringsintervall: 300 sekunder
```

---

## 📱 Praktiska Exempel

### **Exempel 1: Nibe F1245 med 3 rumsgivare**

**Steg 2 - Rumsgivare:**
```
sensor.nibe_indoor_temp_room_1   → Living Room
sensor.nibe_indoor_temp_room_2   → Bedroom
sensor.nibe_indoor_temp_room_3   → Kitchen
```

**Steg 3 - Styrentiteter:**
```
number.nibe_supply_temperature_setpoint  (Den viktigaste!)
climate.heat_pump                        (För av/på-styrning)
```

**Resultat:** Integrationen justerar automatiskt Nibe's tillopptemperatur baserat på de 3 rumsgivarna.

---

### **Exempel 2: Thermia med externa sensorer**

**Steg 2 - Rumsgivare:**
```
sensor.aqara_living_room    → Living Room
sensor.aqara_bedroom        → Bedroom
sensor.aqara_hall          → Hall
```

**Steg 3 - Styrentiteter:**
```
number.thermia_heating_offset
input_number.manual_supply_adjustment
```

**Resultat:** Skickar justeringar till både värmepumpen och en manual-helper.

---

## 🔧 Konfiguration via YAML (för avancerade användare)

Om du föredrar YAML kan du också konfigurera det manuellt:

```yaml
# configuration.yaml
heat_pump_curve_optimizer:
  - name: "Heat Pump Curve"
    heat_pump_entity: "climate.scandinavia_9000"
    outdoor_temp_entity: "sensor.outdoor_temperature"
    room_temp_entities:
      - sensor.living_room_temp
      - sensor.bedroom_temp
      - sensor.kitchen_temp
    room_names:
      - "Living Room"
      - "Bedroom"
      - "Kitchen"
    target_temp: 21
    control_entities:
      - number.heat_pump_supply_setpoint
      - number.heat_pump_curve_offset
    enable_auto_control: true
    min_supply_temp: 30
    max_supply_temp: 70
    optimization_mode: "balanced"
    update_interval: 300
```

---

## 📊 Vilka entiteter att välja

### **Rumsgivare (Steg 2)**
Välj temperaturgivare för rum du vill ha kontroll över:
- **Vårning:** Välja bara 1 sensor kan ge dålig precision
- **Optimal:** 3 sensorer på olika ställen (vardagsrum, sovrum, kök)
- **Maximum:** 5+ sensorer är möjligt men ger marginell nytta

**Hitta dina sensorer:**
1. Home Assistant → Developer Tools → States
2. Sök efter `sensor.*temp*`
3. Notera entity_id för varje rum

---

### **Styrentiteter (Steg 3)**

#### Option A: **Number-entiteter** (Rekommenderat)
```
number.heat_pump_supply_temperature      ← Direkt tillopptemperatur
number.heat_pump_curve_offset            ← Kurvjustering
number.heat_pump_heating_demand          ← Värmebehov
```
✅ Dessa är perfekta för automatisk justering

#### Option B: **Climate-entiteter**
```
climate.heat_pump                         ← Värmepumpens main entity
climate.heat_zones                        ← Zonkontroll
```
⚠️ Begränsad kontroll, bättre för manuell styrning

#### Option C: **Input Number Helpers**
```
input_number.manual_supply_adjustment     ← Du skapar denna själv
input_number.curve_boost                  ← För extra justeringar
```
✅ Bra för testning och kombinerad styrning

---

## ⚙️ Hitta rätt entiteter för din värmepump

### **Nibe Uplink**
```
climate.nibe_f1245                        ← Heat pump
sensor.nibe_outdoor_temp                  ← Outdoor
number.nibe_supply_temperature            ← Supply temp
sensor.nibe_indoor_temp                   ← Indoor (ofta bara en)
```

### **IVT energi**
```
climate.ivt_heat_pump                     
sensor.ivt_outdoor_temperature
sensor.ivt_room_1_temperature
number.ivt_heating_supply_setpoint
```

### **Scandinavia 9000**
```
climate.scandinavia_9000
sensor.scandinavia_outdoor_temp
number.scandinavia_supply_temperature
sensor.scandinavia_indoor_temp_1/2/3
```

**Hitta dina:**
1. Home Assistant UI
2. Developer Tools → States
3. Filtrera på "heat_pump", "temperature", "nibe", etc.

---

## 🎮 Testläge: Utan Autostyrning

Om du är osäker, start utan autostyrning:

**Steg 3:**
```
Entiteter att styra: [Lämna tom]
Aktivera autostyrning: OFF
```

Då får du bara **rekommendationer** i:
- Climate entity attribut
- Sensorer
- Notifications

Du kan styra manuellt tills du känner dig säker.

---

## 🔄 Ändra Konfiguration Senare

För att uppdatera rumsgivare eller styrentiteter:

1. Settings → Integrations
2. Heat Pump Curve Optimizer → Tre prickar → Edit
3. Gå genom stegen och ändra
4. Spara

Eller ta bort och lägg till igen för komplett nystart.

---

## 🐛 Felsökning

### **Rumsgivare läses inte**
- Verifiera entity_id i Developer Tools → States
- Se till att sensorn rapporterar gyldig temperatur
- Kontrollera för typos i entity_id

### **Styrentiteter uppdateras inte**
- Verifiera att entiteten kan sättas (try "Call Service")
- Kontrollera logs för felmeddelanden
- Se till att "Aktivera autostyrning" är ON

### **Ingen rekommendation**
- Vänta 5+ minuter, uppdateringsintervallet är 300 sekunder
- Kontrollera utetemperatursensor
- Se till att minst 1 rumsgivare är aktiv

---

## 📈 Best Practices

1. **Rumsfördelning:** Välj 1 sensor per värmezone
2. **Uppdateringsfrekvens:** 300-600 sekunder är ofta optimal
3. **Måltemperatur:** Samma som din värmepumps inställning
4. **Testning:** Börja med LOW autostyrning, öka gradvis
5. **Monitorering:** Kolla logs första veckan

---

**Nästa steg:** Kom igång med Setup-flödet i Home Assistant!

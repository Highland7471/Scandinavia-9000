# Värmepump Modbus Integration - Snabbreferens

## 📊 Modbus Register Mappning - Värmepump Parafil 2.21.02 KVP

### TEMPERATURER - INPUT REGISTERS (1-50)

| Register | Variabel | Enhet | Min | Max | Skala | Beskrivning |
|----------|----------|-------|-----|-----|-------|-------------|
| 10 | BRINE_IN_TMP | °C | -1250 | 1250 | 0.1 | Brineväxlare ingång (värmekälla in) |
| 11 | BRINE_UT_TMP | °C | -1250 | 1250 | 0.1 | Brineväxlare utgång (värmekälla ut) |
| 12 | UTE_FLAKT_TMP | °C | -1250 | 1250 | 0.1 | Utomhusfläkt temperatur |
| 13 | AVFROSTNING_TMP | °C | -1250 | 1250 | 0.1 | Avfrostning temperatur |
| 14 | AVFROSTNING_TANK_TMP | °C | -1250 | 1250 | 0.1 | Avfrostning tank temperatur |
| 15 | UTETEMPERATUR | °C | -1250 | 1250 | 0.1 | Utetemperatur |
| 16 | DAMPAD_UTETEMPERATUR | °C | -1250 | 1250 | 0.1 | Dämpad utetemperatur |
| 17 | VP_UT_TMP | °C | -1250 | 1250 | 0.1 | Värmepump kondensator utgång (varmt) |
| 18 | VP_IN_TMP | °C | -1250 | 1250 | 0.1 | Värmepump kondensator ingång (kallt) |
| 19 | VVB_TANK_TMP | °C | -1250 | 1250 | 0.1 | Varmvattenberedare tank |
| 20 | FRAMLEDNING_TMP | °C | -1250 | 1250 | 0.1 | Framledning (värmesystem) |
| 21 | TANK1_TMP | °C | -1250 | 1250 | 0.1 | Lagringstank 1 |
| 22 | TANK2_TMP | °C | -1250 | 1250 | 0.1 | Lagringstank 2 |
| 24 | SOL_TAK_TMP | °C | -1250 | 1250 | 0.1 | Solpaneler tak |
| 25 | SOL_IN_TMP | °C | -1250 | 1250 | 0.1 | Solpaneler ingång |
| 26 | SOL_UT_TMP | °C | -1250 | 1250 | 0.1 | Solpaneler utgång |
| 27 | RAD_TANK_TMP | °C | -1250 | 1250 | 0.1 | Radiator tank |
| 28 | RAD_SHUNT1_FL_TMP | °C | -1250 | 1250 | 0.1 | Radiator shunt 1 framledning |
| 29 | RAD_SHUNT2_FL_TMP | °C | -1250 | 1250 | 0.1 | Radiator shunt 2 framledning |
| 30 | RAD_SHUNT3_FL_TMP | °C | -1250 | 1250 | 0.1 | Radiator shunt 3 framledning |
| 31 | RAD_SHUNT4_FL_TMP | °C | -1250 | 1250 | 0.1 | Radiator shunt 4 framledning |
| 32 | ROOM_1_TMP | °C | -1250 | 1250 | 0.1 | Rumstemperatur 1 |
| 33 | ROOM_2_TMP | °C | -1250 | 1250 | 0.1 | Rumstemperatur 2 |
| 34 | ROOM_3_TMP | °C | -1250 | 1250 | 0.1 | Rumstemperatur 3 |
| 35 | ROOM_4_TMP | °C | -1250 | 1250 | 0.1 | Rumstemperatur 4 |
| 36 | HETGAS_TMP | °C | -1250 | 1250 | 0.1 | Hetgastemperatur (kompressor) |
| 37 | SUGGAS_TMP | °C | -1250 | 1250 | 0.1 | Suggas temperatur (kompressor ingång) |
| 38 | FJV_UT_FL_TMP | °C | -1250 | 1250 | 0.1 | Frånluft utgång framledning |
| 39 | FJV_IN_RE_TMP | °C | -1250 | 1250 | 0.1 | Tilluft ingång retur |
| 40 | FJV_IN_FL_TMP | °C | -1250 | 1250 | 0.1 | Tilluft ingång framledning |

---

### KRITISKA TEMPERATURER FÖR ÖVERVAKNING

| Sensor | Normal Intervall | Varning | Kritisk |
|--------|-----------------|---------|---------|
| Brineväxlare ingång (Reg 10) | -5 till 5°C | < -15°C | < -20°C |
| Hetgas (Reg 36) | 50-80°C | > 85°C | > 95°C |
| Framledning (Reg 20) | 35-55°C | < 30°C | < 20°C |
| Varmvattenbereda (Reg 19) | 45-65°C | < 40°C | < 30°C |
| Suggas (Reg 37) | 10-30°C | > 35°C | > 40°C |

---

### INDIKATORER FÖR VÄRMEPUMPENS HÄLSA

```
1. BRINESTRÖMNING
   Beräkna: BRINE_UT (Reg 11) - BRINE_IN (Reg 10)
   - > 2°C: OK
   - 0.5-2°C: Låg strömning
   - < 0.5°C: Möjligt fel i värmekällan

2. VÄRMEPUMPENS COP (Värmefaktor)
   Beräkna ungefär från temperaturskillnader:
   Framledning (Reg 20) - VP_IN (Reg 18) 
   = höga värden = bra effektivitet

3. KONDENSATORBELASTNING
   Hetgas (Reg 36) - VP_UT (Reg 17)
   = temperaturskillnad i kondensator
   - Låg: Värmekällan är kall
   - Hög: Kompressorn arbetar hårt

4. VÄRMEKÄLLAS EFFEKTIVITET
   BRINE_IN (Reg 10) - UTE_TMP (Reg 15)
   = värmekällans temperaturlift från omgivningen
   - Högt värde: Bra värmekälla
   - Lågt värde: Dålig värmekälla / Frysning närmar sig
```

---

### HOLDING REGISTERS - KONFIGURERBARA VÄRDEN (100+)

**OBS:** Exakta adresser behöver verifieras från värmepumpens manual.
Se `heat_pump_params.json` för uppdaterad lista.

```
Intervall 100-200:  Måltemperaturer och ofta inställningar
  - Måltemperatur framledning (vanligtvis ~100-105)
  - Måltemperatur varmvatten (vanligtvis ~110-115)
  - Driftläge (1=värme, 2=kylning, etc.)

Intervall 1000+:    Avancerade inställningar
  - Värmekällkalibrering
  - Kompressorkontroll
  - Värmecirkulation parametrar
```

**VARNING:** Ändra aldrig holding registers utan att först:
1. Läsa värmepumpens officiella manual
2. Kontakta tillverkaren
3. Testa på låg värmelast

---

### HOME ASSISTANT YAML TEMPLATE

```yaml
# Brineströmningskontroll
template:
  - sensor:
      - name: "VP - Brineströmning Status"
        unique_id: vp_brine_flow_status
        state: >
          {% set diff = float(states('sensor.varmepump_brinevaxxlare_utgange')) - 
                        float(states('sensor.varmepump_brinevaxxlare_ingange')) %}
          {% if diff > 2 %}
            OK ({{ diff|round(1) }}°C)
          {% elif diff > 0.5 %}
            Låg ({{ diff|round(1) }}°C)
          {% else %}
            VARNING - Möjligt fel
          {% endif %}

      - name: "VP - Värmepumpens COP"
        unique_id: vp_cop
        unit_of_measurement: "W/W"
        state: >
          {% set fl = float(states('sensor.varmepump_framledning')) %}
          {% set vp_in = float(states('sensor.varmepump_kondensatorvatskereturn')) %}
          {% if vp_in > 0 %}
            {{ (fl / (fl - vp_in) if (fl - vp_in) > 0 else 0)|round(1) }}
          {% else %}
            unknown
          {% endif %}
```

---

### PYTHON SNABBREFERENS

```python
# Läs temperatur från register
from pymodbus.client import ModbusTcpClient

client = ModbusTcpClient('192.168.1.100')
client.connect()

# Läs BRINE_IN_TMP från register 10
result = client.read_input_registers(10, 1)
raw_value = result.registers[0]

# Konvertera till temperatur (skala 0.1 = dividera med 10)
# Och hantera som signed int
if raw_value > 32767:
    raw_value = raw_value - 65536
temperature = raw_value / 10

print(f"Brineväxlare ingång: {temperature}°C")
```

---

## 📱 MODBUS TCP ANSLUTNINGSPARAMETRAR

| Parameter | Värde |
|-----------|-------|
| Protocol | TCP/IP |
| Port | 502 |
| Slave ID | 1 (vanligen) |
| Input Registers | 1-50 (temperaturer) |
| Holding Registers | 100+ (inställningar) |
| Data Type | 16-bit signed/unsigned |
| Timeout | 5-10 sekunder |
| Retry Delay | 100-500 ms |

---

## 🔗 ANVÄNDEBAR LÄNKSAMMLING

- **Home Assistant Modbus Integration**: https://www.home-assistant.io/integrations/modbus/
- **Pymodbus Library**: https://pymodbus.readthedocs.io/
- **Modbus-IDA Organisation**: http://www.modbus.org/
- **Värmepump Parafil Manual**: [Kontakta tillverkaren]

---

**Version:** 1.0 | **Uppdaterad:** 2026-11-26

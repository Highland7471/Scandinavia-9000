# Värmepump Modbus Integration - PRAKTISKA EXEMPEL

## 🏠 Exempel 1: Enkel temperaturövervakning i Home Assistant

### Skapa en enkel dashboard

```yaml
type: grid
cards:
  - type: entities
    title: Värmepump Temperaturer
    entities:
      - sensor.varmepump_brinevaxxlare_ingange_c
      - sensor.varmepump_brinevaxxlare_utgange_c
      - sensor.varmepump_utetemperatur_c
      - sensor.varmepump_framledning_c
      - sensor.varmepump_hetgas_temperatur_c
      - sensor.varmepump_varmvattenbereda_tanken_c

  - type: custom:mini-graph-card
    entities:
      - sensor.varmepump_framledning_c
      - sensor.varmepump_brinevaxxlare_ingange_c
    title: Framledning vs Brine
    hours_to_show: 24
```

---

## 🔔 Exempel 2: Automatisk varning vid låg brinetemperatur

```yaml
automation:
  - alias: "Värmepump - Låg brinetemperatur"
    trigger:
      platform: numeric_state
      entity_id: sensor.varmepump_brinevaxxlare_ingange_c
      below: -15
      for: "00:05:00"
    action:
      - service: notify.mobile_app_<din_telefon>
        data:
          title: "⚠️ Värmepump Varning"
          message: |
            Brineväxlare ingångstemperatur är låg (< -15°C)
            
            Kontrolllista:
            • Är värmekällan täckt av snö/is?
            • Är cirkulationen i order?
            • Är frysskyddet tillräckligt?
      - service: persistent_notification.create
        data:
          title: "Värmepump Varning - Låg brine"
          message: "Brinetemperaturen sjönk under -15°C"
          notification_id: "vp_brine_low"
```

---

## 📊 Exempel 3: Effektivitetsöversikt med templates

```yaml
template:
  - sensor:
      # Brineströmning - indikator för värmekällans hälsa
      - name: "VP - Brineströmning Status"
        unique_id: vp_brine_flow_status
        icon: "mdi:water-check"
        state: >
          {% set brine_in = states('sensor.varmepump_brinevaxxlare_ingange_c') | float(0) %}
          {% set brine_ut = states('sensor.varmepump_brinevaxxlare_utgange_c') | float(0) %}
          {% set diff = brine_ut - brine_in %}
          
          {% if diff > 2 %}
            OK
          {% elif diff > 0.5 %}
            Låg
          {% else %}
            PROBLEM
          {% endif %}
        
        attributes:
          differens_celsius: >
            {% set brine_in = states('sensor.varmepump_brinevaxxlare_ingange_c') | float(0) %}
            {% set brine_ut = states('sensor.varmepump_brinevaxxlare_utgange_c') | float(0) %}
            {{ (brine_ut - brine_in) | round(1) }}
          rekommendation: >
            {% set diff = (states('sensor.varmepump_brinevaxxlare_utgange_c') | float(0)) - 
                          (states('sensor.varmepump_brinevaxxlare_ingange_c') | float(0)) %}
            {% if diff > 2 %}
              Värmekällans strömning är normal
            {% elif diff > 0.5 %}
              Värmekällans strömning är låg - kontrollera brinecirkulation
            {% else %}
              VARNING: Möjligt stopp i värmekällan eller ledning täckt av is
            {% endif %}

      # Värmepumpens ungefärliga effektivitet
      - name: "VP - Effektivitet Indikation"
        unique_id: vp_efficiency_indicator
        icon: "mdi:flash"
        state: >
          {% set fl = states('sensor.varmepump_framledning_c') | float(0) %}
          {% set vp_in = states('sensor.varmepump_kondensatorvatskereturn_c') | float(0) %}
          {% set hetgas = states('sensor.varmepump_hetgas_temperatur_c') | float(0) %}
          
          {% if fl > 50 and hetgas > 80 %}
            Låg
          {% elif fl > 45 and hetgas < 80 %}
            Normal
          {% elif fl > 40 and hetgas < 70 %}
            Bra
          {% else %}
            Okänd
          {% endif %}
        
        attributes:
          framledning_celsius: "{{ states('sensor.varmepump_framledning_c') }}"
          hetgas_celsius: "{{ states('sensor.varmepump_hetgas_temperatur_c') }}"
          varmkalla_celsius: "{{ states('sensor.varmepump_brinevaxxlare_ingange_c') }}"

      # Varmvattentank övervakare
      - name: "VP - Varmvattenövervakning"
        unique_id: vp_hotwater_monitoring
        icon: "mdi:water-thermometer"
        state: >
          {% set vvb = states('sensor.varmepump_varmvattenbereda_tanken_c') | float(0) %}
          
          {% if vvb > 55 %}
            Varmtillräckligt
          {% elif vvb > 45 %}
            OK
          {% elif vvb > 35 %}
            Låg
          {% else %}
            KRITISKT LÅGT
          {% endif %}
        
        attributes:
          tank_temperatur: "{{ states('sensor.varmepump_varmvattenbereda_tanken_c') }}"
          rekommendation: >
            {% set vvb = states('sensor.varmepump_varmvattenbereda_tanken_c') | float(0) %}
            {% if vvb < 40 %}
              Varmvattentanken är för kall. Elkassetten bör slå in eller värmepumpen har problem.
            {% elif vvb < 50 %}
              Varmvattentanken är låg. Värmepumpen arbetar, men varmvattnet tar tid.
            {% else %}
              Varmvattentanken är bra fylld.
            {% endif %}
```

---

## 🐍 Exempel 4: Python testning

```python
#!/usr/bin/env python3
"""
Enkel test av värmepumpen
"""

from pymodbus.client import ModbusTcpClient
import time

# Anslut till värmepumpen
client = ModbusTcpClient('192.168.1.100')
if not client.connect():
    print("Kunde inte ansluta!")
    exit(1)

print("✓ Ansluten till värmepumpen")
print()

# Läs brinetemperaturer
print("🌡️  BRINEVÄXLARE (Värmekälla)")
print("=" * 40)

brine_in = client.read_input_registers(10, 1).registers[0]
brine_ut = client.read_input_registers(11, 1).registers[0]

# Konvertera från signed int
if brine_in > 32767:
    brine_in = brine_in - 65536
if brine_ut > 32767:
    brine_ut = brine_ut - 65536

# Applicera scale (0.1 för temperaturer)
brine_in_temp = brine_in / 10
brine_ut_temp = brine_ut / 10
delta = brine_ut_temp - brine_in_temp

print(f"Ingång:         {brine_in_temp:6.1f}°C")
print(f"Utgång:         {brine_ut_temp:6.1f}°C")
print(f"Differens:      {delta:6.1f}°C")

if delta > 2:
    print("Status:         ✓ OK - Normal strömning")
elif delta > 0.5:
    print("Status:         ⚠️  Låg strömning")
else:
    print("Status:         ✗ PROBLEM - Kontrollera värmekälla")

print()
print("🌡️  VÄRMEPUMPEN")
print("=" * 40)

# Läs värmepumptemperaturer
vp_ut = client.read_input_registers(17, 1).registers[0]  # Hot
vp_in = client.read_input_registers(18, 1).registers[0]  # Cold
hetgas = client.read_input_registers(36, 1).registers[0]
suggas = client.read_input_registers(37, 1).registers[0]

# Konvertera
for val in [vp_ut, vp_in, hetgas, suggas]:
    if val > 32767:
        val = val - 65536

vp_ut_temp = vp_ut / 10
vp_in_temp = vp_in / 10
hetgas_temp = hetgas / 10
suggas_temp = suggas / 10

print(f"Kondensator UT: {vp_ut_temp:6.1f}°C (varmt)")
print(f"Kondensator IN: {vp_in_temp:6.1f}°C (kallt)")
print(f"Hetgas:         {hetgas_temp:6.1f}°C")
print(f"Suggas:         {suggas_temp:6.1f}°C")

if hetgas_temp > 85:
    print("Status:         ⚠️  VARNING - Högt hetgas!")
elif hetgas_temp > 80:
    print("Status:         ⚠️  Högt hetgas")
else:
    print("Status:         ✓ OK")

print()
print("🌡️  VÄRMESYSTEM")
print("=" * 40)

# Läs värmesystem
fl = client.read_input_registers(20, 1).registers[0]
vvb = client.read_input_registers(19, 1).registers[0]
ute = client.read_input_registers(15, 1).registers[0]

if fl > 32767:
    fl = fl - 65536
if vvb > 32767:
    vvb = vvb - 65536
if ute > 32767:
    ute = ute - 65536

fl_temp = fl / 10
vvb_temp = vvb / 10
ute_temp = ute / 10

print(f"Framledning:    {fl_temp:6.1f}°C")
print(f"Varmvatten:     {vvb_temp:6.1f}°C")
print(f"Utomhus:        {ute_temp:6.1f}°C")

if fl_temp < 30:
    print("Status:         ✗ Låg framledning!")
elif fl_temp < 35:
    print("Status:         ⚠️  Låg framledning")
else:
    print("Status:         ✓ OK")

client.close()
print()
print("✓ Test slutfört")
```

**Kör:**
```bash
python test_varmepump.py
```

**Output:**
```
✓ Ansluten till värmepumpen

🌡️  BRINEVÄXLARE (Värmekälla)
========================================
Ingång:          -3.5°C
Utgång:          -1.2°C
Differens:        2.3°C
Status:          ✓ OK - Normal strömning

🌡️  VÄRMEPUMPEN
========================================
Kondensator UT:  52.5°C (varmt)
Kondensator IN:  48.3°C (kallt)
Hetgas:          72.1°C
Suggas:          18.5°C
Status:          ✓ OK

🌡️  VÄRMESYSTEM
========================================
Framledning:     48.3°C
Varmvatten:      53.2°C
Utomhus:          -2.1°C
Status:          ✓ OK

✓ Test slutfört
```

---

## 🔧 Exempel 5: Felsökningsmall

```python
# Felsökning - Värmepumpen svarar inte

from pymodbus.client import ModbusTcpClient
import sys

host = sys.argv[1] if len(sys.argv) > 1 else "192.168.1.100"

print(f"🔍 Testar anslutning till {host}...")
print()

# Test 1: TCP-anslutning
try:
    client = ModbusTcpClient(host, timeout=3)
    if client.connect():
        print("✓ TCP-anslutning OK")
    else:
        print("✗ TCP-anslutning MISSLYCKAD")
        print("  Möjliga orsaker:")
        print("  1. Värmepumpens IP-adress är fel")
        print("  2. Värmepumpen är offline")
        print("  3. Porten 502 är blockerad av brandvägg")
        sys.exit(1)
except Exception as e:
    print(f"✗ TCP-fel: {e}")
    sys.exit(1)

# Test 2: Läsa register
try:
    result = client.read_input_registers(10, 1, unit=1)
    if not result.isError():
        print("✓ Modbus läsning OK")
        print(f"  Register 10: {result.registers[0]}")
    else:
        print("✗ Modbus läsning MISSLYCKAD")
        print("  Möjliga orsaker:")
        print("  1. Modbus TCP är inte aktiverat på värmepumpen")
        print("  2. Slave ID är fel (vanligtvis 1)")
        print("  3. Värmepumpens register 10 kanske inte stöds")
except Exception as e:
    print(f"✗ Modbus-fel: {e}")

client.close()
print()
print("🔍 Testning slutförd")
```

---

## 📌 Memoindex

- **Viktiga register:** 10 (brine in), 11 (brine ut), 20 (framledning), 36 (hetgas)
- **Normal brine differens:** > 2°C
- **Normal hetgas:** 50-80°C
- **Normal framledning:** 35-55°C
- **Scale-faktor:** 0.1 för temperaturer (dividera med 10)
- **Data typ:** int16 för temperaturer
- **Modbus port:** 502

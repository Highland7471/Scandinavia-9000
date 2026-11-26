# Värmepump Parafil 2.21.02 KVP - Modbus Integration

En komplett Modbus TCP-integration för värmepumpen **Parafil 2.21.02 KVP** till Home Assistant.

## 📋 Innehål

Denna integration innehåller:

- **113 registermappningar** extraherade från värmepumpens dokumentation
- **47 temperatursensorer** för övervakning
- **Skrivbara parametrar** för att ändra inställningar
- **Automatiska varningar** vid anomalier
- **Python CLI-verktyg** för direkttestning mot värmepumpen
- **Template sensorer** för beräknad effektivitet

## 🚀 Snabbstart

### 1. Home Assistant Integration

**Steg 1: Kopiera YAML-konfigurationen**

Du har två alternativ:

#### Option A: Enkel konfiguration (rekommenderad för nybörjare)
```bash
cp home_assistant_modbus_config.yaml /path/to/homeassistant/config.yaml
```

#### Option B: Avancerad konfiguration (med skrivbara parametrar)
```bash
cp home_assistant_modbus_advanced.yaml /path/to/homeassistant/config.yaml
```

**Steg 2: Uppdatera värmepumpens IP-adress**

I YAML-filen, byt:
```yaml
host: 192.168.1.100  # <-- Uppdatera hit
```

**Steg 3: Ladda om Home Assistant**

```
Developer Tools > YAML > Modbus > Reload Modbus
```

Eller starta om Home Assistant helt.

**Steg 4: Verifiera**

Gå till **Developer Tools > States** och sök efter `vp_` för att se alla värmepump-sensorer.

### 2. Python CLI-verktyg (för testning)

Installera Modbus-biblioteket:
```bash
pip install pymodbus
```

**Läs alla temperaturer:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 read-all
```

**Läs status-flaggor:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 read-status
```

**Sök efter specific parameter:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 search BRINE
```

**Läs ett specifikt register:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 read 10
```

**Skriv värde (VAR FÖRSIKTIG!):**
```bash
python heat_pump_modbus_client.py 192.168.1.100 write 100 500
```

## 📊 Parametrar från Excel-filen

Totalt **113 parametrar** extraherade:

### Temperaturgivare (47 st)
- Brineväxlare ingång/utgång
- Utetemperatur (flera mäter)
- Värmepump kondensator in/ut
- Varmvattenberedare
- Framledning
- Lagringstankar (Tank1, Tank2)
- Solpaneler (tak, ingång, utgång)
- Radiator shuntar
- Rumstemperaturer (4 st)
- Kompressorgaser (hetgas, suggas)
- Ventilations in/ut

### Statusflaggor & Inställningar (66 st)
- Driftskontroll
- Alarmkoder
- Växlarpositioner
- Parameterinställningar
- Räknare och energiförbrukning

### Modbus Adresser
```
Intervall 1-50:     Input registers (temperaturer & status)
Intervall 100-200:  Holding registers (inställningar)
Intervall 1000+:    Utökade inställningar
```

## 🔧 Anpassning för dina behov

### Lägga till ytterligare temperatursensor

1. Öppna `heat_pump_params.json` och hitta rätt parameter
2. Lägg till i YAML:

```yaml
sensor:
  - platform: modbus
    name: "Värmepump - Min parameter"
    unique_id: vp_min_param
    scan_interval: 30
    unit_of_measurement: "°C"
    registers:
      - name: "MIN_PARAM"
        hub: värmepump_parafil
        address: XXX          # Från JSON-filen
        input_type: input
        data_type: int16
        scale: 0.1            # Från JSON-filen
```

### Lägga till skrivbar parameter

För att kunna ändra en inställning från Home Assistant:

```yaml
number:
  - platform: modbus
    name: "Värmepump - Min Inställning"
    unique_id: vp_min_setting
    unit_of_measurement: "°C"
    min_value: 20
    max_value: 60
    step: 1
    registers:
      - name: "MIN_SETTING"
        hub: värmepump_parafil
        address: XXX          # HOLDING register (vanligtvis > 100)
        input_type: holding
        data_type: int16
        scale: 0.1
```

## ⚠️ Viktiga säkerhetshänsyn

1. **Skrivbara parametrar**: Modifiering av värmepumpsinställningar kan påverka effektivitet och livslängd
2. **Datatyper**: Falskt format kan skada enheten - verifiera alltid register-adress och datatyp
3. **Scale-faktorer**: Många värden måste skalas (ofta /10 för temperaturer)
4. **IP-adress**: Värmepumpen måste vara på samma nätverk och ha fast IP-adress

## 🐛 Felsökning

### Sensorer visar "unknown"
1. Verifiera värmepumpens IP-adress är korrekt
2. Ping värmepumpen: `ping 192.168.1.100`
3. Kontrollera Modbus port 502 är öppen
4. Se Home Assistant-loggen: `Settings > System > Logs`

### Fel vid läsning av vissa register
- Det registret kanske inte stöds av värmepumpen
- Datatyp kan vara fel
- Prova med Python-verktyget för att debug

### Värmepumpen svarar inte
- Starta om värmepumpen
- Kontrollera Ethernet-anslutning
- Se värmepumpens manuell för Modbus TCP-inställningar

## 📈 Exempel på automatiseringar

Låg brinetemperatur varning:
```yaml
automation:
  - alias: "VP - Låg brine"
    trigger:
      platform: numeric_state
      entity_id: sensor.varmepump_brinevaxxlare_ingange
      below: -15
      for: "00:05:00"
    action:
      service: persistent_notification.create
      data:
        title: "Värmepump Varning"
        message: "Brinetemperatur är låg"
```

## 📝 Filer i denna katalog

```
├── home_assistant_modbus_config.yaml     # Enkel Home Assistant config
├── home_assistant_modbus_advanced.yaml   # Avancerad config med skrivbara params
├── heat_pump_modbus_client.py           # Python CLI-verktyg
├── heat_pump_params.json                 # Alla 113 parametrar från Excel
├── all_heat_pump_params.json            # Utökad info om parametrar
├── extract_params.py                     # Script för att extrahera från Excel
└── README.md                             # Den här filen
```

## 🔌 Värmepumpen Parafil 2.21.02 KVP

**Specifikationer:**
- Modbus TCP-port: 502 (standard)
- Registerformat: 16-bit signed/unsigned integers
- Temperaturskala: Ofta 1/10 °C (scale 0.1)
- Input registers: 1-50 (temperaturer, status)
- Holding registers: 100+ (inställningar)

**Viktiga register:**
- 10-40: Temperaturer
- 100-150: Måltemperaturer & inställningar
- 117: Kylatank cut-off

## 📞 Support & Resurser

- Värmepumpens manual: Se Parafil 2.21.02 KVP documentation
- Home Assistant Modbus: https://www.home-assistant.io/integrations/modbus/
- Pymodbus dokumentation: https://pymodbus.readthedocs.io/

## 📄 Licens

Denna integration baseras på värmepumpens officiella Modbus-protokoll.

---

**Version:** 1.0  
**Uppdaterad:** 2026-11-26  
**Parametrar:** 113 från Parafil 2.21.02 KVP (002)

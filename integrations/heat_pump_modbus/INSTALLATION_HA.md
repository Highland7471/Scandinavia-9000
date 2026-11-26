# INSTALLATION AV VÄRMEPUMP MODBUS INTEGRATION I HOME ASSISTANT

## ✓ STATUS: Värmepumpen är redan ansluten och svarar!

Värmepumpen på **192.168.50.230** (Slave ID: 127) fungerar och svarar på Modbus TCP-förfrågningar.

---

## INSTALLATION STEG-FÖR-STEG

### Steg 1: Öppna Home Assistant configuration.yaml

1. Logga in på Home Assistant
2. Gå till **Settings > System > Folders & Services**
3. Klicka på **File Editor** (eller använd din favoriteditor)
4. Öppna `configuration.yaml`

### Steg 2: Kopiera Modbus-konfigurationen

Öppna denna fil:
```
C:\temp\Scandinavia-9000\integrations\heat_pump_modbus\config\home_assistant_modbus_config.yaml
```

Kopiera **ALLT innehållet** (hela filen).

### Steg 3: Klistra in i configuration.yaml

Klistra in innehållet i din `configuration.yaml`. Det bör se ut ungefär så här:

```yaml
modbus:
  - name: "värmepump_parafil"
    type: tcp
    host: 192.168.50.230
    port: 502
    delay: 100
    timeout: 5
    retries: 3
    retry_on_empty: true
    slave: 127

sensor:
  - platform: modbus
    name: "Värmepump - Brineväxlare ingång (°C)"
    # ... och många fler sensorer ...
```

### Steg 4: Spara konfigurationen

1. Spara `configuration.yaml`
2. I Home Assistant, gå till **Settings > System**
3. Klicka på **Restart Home Assistant**
4. Vänta på att Home Assistant startar om (~2-3 minuter)

### Steg 5: Verifiera installation

Efter omstart:

1. Gå till **Settings > Devices & Services**
2. Klicka på **Modbus** (eller sök)
3. Du bör se en enhet kallad **värmepump_parafil**
4. Klicka på den för att se alla sensorer

**Du bör se 19 nya sensorer:**
- Brineväxlare ingång/utgång
- Utetemperatur
- Värmepumpens kondensator
- Värmvatten temperaturer
- Framledning/returledning
- Och flera andra...

---

## VERIFIERA SENSORERNA

Gå till **Settings > Entities** och sök efter:
```
vp_
```

Du bör se sensorer som:
- `sensor.värmepump_brineväxlare_ingång_c` (°C)
- `sensor.värmepump_brineväxlare_utgång_c` (°C)
- `sensor.värmepump_utetemperatur_c` (°C)
- osv.

---

## SKAPA DASHBOARD

Nu kan du skapa ett dashboard för värmepumpen:

1. Gå till **Dashboards**
2. Skapa ett nytt dashboard
3. Lägg till kort för värmepumpens sensorer
4. Organisera efter behov (temperaturer, status, etc.)

---

## FELSÖKNING

### Värmepumpen svarar inte

1. Verifiera att värmepumpen är på och ansluten till nätverket
2. Ping värmepumpen: `ping 192.168.50.230`
3. Test med Python CLI:
   ```
   cd C:\temp\Scandinavia-9000\integrations\heat_pump_modbus\tools
   python heat_pump_modbus_client.py 192.168.50.230 read-status
   ```

### Sensorer visas inte

1. Kontrollera Home Assistant-loggar: **Settings > System > Logs**
2. Sök efter "modbus" för felmeddelanden
3. Verifiera att YAML-syntaxen är korrekt (tabulatorer/mellanslag)
4. Starta om Home Assistant igen

### Värmepumpstatus visar "Frånkopplad"

Det är normalt! Det innebär bara att värmepumpen inte är i drift just nu. Värdena uppdateras när värmepumpen arbetar.

---

## NÄSTA STEG

### 1. Skapa automationer
Du kan nu skapa automationer som:
- Skicka varningar när temperaturer är för låga/höga
- Stänga av värme när det är för varmt
- Logga data för analys

### 2. Läs mer dokumentation
Se mappan:
```
C:\temp\Scandinavia-9000\integrations\heat_pump_modbus\docs\
```

Viktiga dokument:
- `PRAKTISKA_EXEMPEL.md` - Kodexempel för automationer
- `QUICK_REFERENCE.md` - Snabb referens för alla parametrar
- `integration_guide.html` - Interaktiv webbguide

### 3. Avancerad konfiguration
Filen `home_assistant_modbus_advanced.yaml` innehåller:
- Skrivbar register för att ändra värmepumpsinställningar
- Fler sensorer för detaljerad övervak ning
- Manuella kontroller

---

## TEKNISKA DETALJER

**Värmepump:** Parafil 2.21.02 KVP
**Modbus:** TCP-anslutning (Modbus TCP)
**Anslutning:**
- IP-adress: 192.168.50.230
- Port: 502 (standard Modbus TCP port)
- Slave ID: 127
- Temperaturskala: 0.1°C (värdena från värmepumpen är i 1/10°C)

**Registertyper:**
- Input registers 1-50: Läsbar data
- Holding registers 100+: Skrivbar data

---

## GITHUB REPOSITORY

All kod och dokumentation finns på:
```
https://github.com/Highland7471/Scandinavia-9000
```

Integrationsmappen:
```
integrations/heat_pump_modbus/
├── config/              (YAML-konfiguration)
├── tools/               (Python CLI-verktyg)
├── docs/                (Dokumentation)
└── data/                (Parameter-JSON)
```

---

**Lycka till med din värmepumpsintegration! 🔥**

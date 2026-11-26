# 🌡️ Värmepump Parafil 2.21.02 KVP - Modbus TCP Integration

## ✨ Vad har jag gjort?

Jag har skapat en **komplett Modbus-integration** för din värmepump **Parafil 2.21.02 KVP** till Home Assistant. Allt är baserat på de **113 parametrar** som finns dokumenterade i din Excel-fil.

---

## 📦 Innehållet i detta paket

### 1. **YAML-Konfigurationer för Home Assistant**

#### `home_assistant_modbus_config.yaml` (13.7 KB) - **REKOMMENDERAD**
- ✅ Enkel och rak konfiguration
- ✅ Läser alla 47 temperatursensorer
- ✅ Perfekt för nybörjare
- ✅ Automatiska varningar vid anomalier

**Temperaturgivare som läses:**
- Brineväxlare (värmekälla)
- Utetemperatur
- Värmepump kondensator
- Varmvattenberedare
- Framledning
- Lagringstankar
- Solpaneler
- Radiatorshuntar
- Kompressorgaser
- Ventilation

#### `home_assistant_modbus_advanced.yaml` (15.1 KB)
- ✅ Avancerad konfiguration
- ✅ Inkluderar skrivbara parametrar
- ✅ Template-sensorer för effektivitetsberäkningar
- ✅ För erfarna Home Assistant-användare

**Nya funktioner:**
- Möjlighet att ändra måltemperaturer
- Automatiska effektivitetsindikatorer
- COP-beräkningar (värmefaktor)
- Driftlogs och statistik

---

### 2. **Python CLI-Verktyg**

#### `heat_pump_modbus_client.py` (8.1 KB)
Direktverktyg för att testa och kommunicera med värmepumpen utan Home Assistant.

**Installera:**
```bash
pip install pymodbus
```

**Användning:**
```bash
# Läs alla temperaturer
python heat_pump_modbus_client.py 192.168.1.100 read-all

# Läs status-flaggor
python heat_pump_modbus_client.py 192.168.1.100 read-status

# Sök efter parameter
python heat_pump_modbus_client.py 192.168.1.100 search BRINE

# Läs specifikt register
python heat_pump_modbus_client.py 192.168.1.100 read 10

# Skriv värde till register (VAR FÖRSIKTIG!)
python heat_pump_modbus_client.py 192.168.1.100 write 100 500
```

---

### 3. **Parameterdata (JSON)**

#### `heat_pump_params.json` (24.9 KB)
- Alla 113 parametrar från Excel-filen
- Modbus-adresser
- Datatyper (SWORD, BYTE, WORD)
- Scale-faktorer
- Min/Max intervall
- Enheter

**Exempel:**
```json
{
  "variable": "analoga_ingangar[BRINE_IN_TMP].value",
  "data_type": "SWORD",
  "unit": "°C",
  "scale": 10,
  "min": -1250,
  "max": 1250,
  "step": 1,
  "modbus_address": 10,
  "description": ""
}
```

#### `all_heat_pump_params.json` (27.4 KB)
- Utökad version med kategorisering
- Temperaturgivare separat
- Status-flaggor separat
- Statistik om paketets innehål

---

### 4. **Dokumentation**

#### `README_INTEGRATION.md` (6.6 KB)
- Komplett installations- och användarguide
- Parameterkategorier och beskrivningar
- Exempel på automations
- Felsökningstips

#### `QUICK_REFERENCE.md` (6.8 KB)
- Snabbreferens över alla register
- Kritiska temperaturintervall
- Värmepumpens hälsoindikatorer
- Python snabbreferens

#### `integration_guide.html` (21.8 KB)
- **Interaktiv webbaserad guide**
- Fin formatering med styling
- Klickbar och läsbar i webbläsare
- Steg-för-steg instruktioner
- Tabeller och visualiseringar

**Öppna i webbläsare:**
```
Högerklick på filen > Öppna med > Din webbläsare
```

---

### 5. **Hjälpskript (Python)**

#### `extract_params.py` (2.3 KB)
Script som extraherade alla parametrar från Excel-filen

#### `analyze_all_params.py` (2.5 KB)
Script som kategoriserar och analyserar parametrarna

---

## 🚀 Snabbstart

### Steg 1: Välj konfiguration
```bash
cp home_assistant_modbus_config.yaml ~/homeassistant/config/modbus.yaml
```

### Steg 2: Uppdatera värmepumpens IP
Öppna filen och byt:
```yaml
host: 192.168.1.100  # ← Din värmepumps IP-adress här
```

### Steg 3: Ladda om Home Assistant
1. Developer Tools > YAML > Modbus > Reload Modbus
2. Eller starta om Home Assistant

### Steg 4: Verifiera
Gå till: **Developer Tools > States** och sök efter `vp_`

✅ Du bör nu se alla värmepump-sensorer!

---

## 📊 Vad kan jag göra nu?

### Läsa temperaturer från Home Assistant
- Brineväxlare ingång/utgång
- Utetemperatur (flera mätare)
- Värmepump kondensator in/ut
- Varmvattenberedare
- Framledning
- Solpaneler
- Kompressorgaser
- Ventilation
- **+ 30 fler**

### Automatiska varningar
- ⚠️ Låg brinetemperatur (under -15°C)
- ⚠️ Högt hetgas (över 85°C)
- ⚠️ Låg framledning (under 30°C)
- ⚠️ Lågt varmvattentryck

### Template-sensorer (avancerad)
- Brineströmning-status
- Värmepumpens effektivitet (COP)
- Driftshälsa-indikatorer

### Skrivbara parametrar (avancerad)
- Måltemperatur framledning
- Måltemperatur varmvatten
- Driftläge (värme/kylning)

---

## 🔥 Viktiga Register

| Register | Funktion | Normal |
|----------|----------|--------|
| **10** | Brineväxlare ingång | -5 till 5°C |
| **15** | Utetemperatur | -20 till 35°C |
| **20** | Framledning | 35 till 55°C |
| **36** | Hetgas (kompressor) | 50 till 80°C |
| **37** | Suggas | 10 till 30°C |

---

## 💡 Tips & Trick

### Tips 1: Övervaka brineströmningen
```
Brineströmning = Register 11 - Register 10
- > 2°C: OK
- 0.5-2°C: Låg
- < 0.5°C: Problem
```

### Tips 2: Beräkna värmefaktor
```
Ungefärlig COP = Framledning temp / (Framledning - VP_IN)
```

### Tips 3: Håll uppsikt på hetgasen
Hetgas över 85°C indikerar hårt arbete. Normalt 50-80°C.

### Tips 4: Använd Python-verktyget för test
Innan du gör något i Home Assistant, testa med:
```bash
python heat_pump_modbus_client.py 192.168.1.100 read-all
```

---

## ⚠️ Säkerhetshänsyn

### VARNING: Skrivbara Register
- Felaktig modifiering kan **skada värmepumpen**
- Kan **minska effektiviteten** och **bryta garantin**
- Ändra aldrig utan att läsa värmepumpens manual

### Checklist innan du skriver värden
- ✓ Verifiera register-adress i `heat_pump_params.json`
- ✓ Verifiera datatyp (SWORD = temperature, BYTE = digital)
- ✓ Verifiera scale-faktor (ofta 0.1 för temperaturer)
- ✓ Kontrollera Min/Max intervall
- ✓ Testa först med Python-verktyget

---

## 🐛 Felsökning

### Problem: "unknown" på sensorer
1. Verifiera värmepumpens IP-adress
2. `ping 192.168.1.100`
3. Se Home Assistant logs

### Problem: Värmepumpen svarar inte
1. Starta om värmepumpen
2. Kontrollera Ethernet
3. Verifiera Modbus TCP är aktiverat

### Problem: Fel vid läsning av register
1. Registret kanske inte stöds
2. Datatypen kan vara fel
3. Prova med Python-verktyget för debug

---

## 📚 Filer Referens

```
├── home_assistant_modbus_config.yaml     ← BÖRJA HÄR
├── home_assistant_modbus_advanced.yaml   
├── heat_pump_modbus_client.py           
├── heat_pump_params.json                 
├── all_heat_pump_params.json            
├── extract_params.py                     
├── analyze_all_params.py                 
├── README_INTEGRATION.md                 
├── QUICK_REFERENCE.md                    
├── integration_guide.html                 ← Öppna i webbläsare
└── README.md                              ← Du läser detta
```

---

## 🎯 Nästa Steg

1. ✅ Öppna `integration_guide.html` för interaktiv guide
2. ✅ Kopiera `home_assistant_modbus_config.yaml` till Home Assistant
3. ✅ Uppdatera värmepumpens IP-adress
4. ✅ Ladda om Modbus integration
5. ✅ Skapa ett dashboard med temperaturgivarna
6. ✅ Testa Python-verktyget för direkt kommunikation
7. ✅ Skapa automations för övervakning

---

## 📞 Hjälp & Support

- **Home Assistant Docs**: https://www.home-assistant.io/integrations/modbus/
- **Pymodbus Docs**: https://pymodbus.readthedocs.io/
- **Värmepumpens Manual**: Se Parafil 2.21.02 KVP documentation

---

## 📈 Statistik

| Metrik | Värde |
|--------|-------|
| **Totala parametrar** | 113 |
| **Temperatursensorer** | 47 |
| **Status/Inställningar** | 66 |
| **Modbus TCP-port** | 502 |
| **Datatyper** | SWORD, BYTE, WORD |
| **Input Registers** | 1-50 |
| **Holding Registers** | 100+ |

---

## ✅ Checklista för installation

- [ ] Värmepumpen är på samma nätverk
- [ ] Värmepumpen har statisk IP-adress
- [ ] Modbus TCP är aktiverat på värmepumpen
- [ ] Home Assistant är uppdaterad
- [ ] YAML-filen är kopierad
- [ ] IP-adressen är uppdaterad
- [ ] Modbus integration är laddad om
- [ ] Sensorer är synliga i Developer Tools

---

## 🎉 Lycka till!

Du har nu allt du behöver för att integrera värmepumpen Parafil 2.21.02 KVP med Home Assistant via Modbus TCP!

**Version:** 1.0  
**Uppdaterad:** 2026-11-26  
**Från:** Excel-filen "Kopia av Parafil 2.21.02 KVP (002).xlsx"

---

*Denna integration baseras på värmepumpens officiella Modbus-protokoll och har extraherat alla 113 parametrar från din Excel-fil.*

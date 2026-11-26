# 🎯 VÄRMEPUMP MODBUS INTEGRATION - STEG-FÖR-STEG GUIDE

## 📋 FÖRE DU BÖRJAR

✅ **Checklist:**
- [ ] Du har värmepumpen Parafil 2.21.02 KVP
- [ ] Du har Excel-filen "Kopia av Parafil 2.21.02 KVP (002).xlsx"
- [ ] Du har Home Assistant installerat
- [ ] Du känner till värmepumpens IP-adress (eller kan hitta den)
- [ ] Värmepumpen och Home Assistant är på samma nätverk
- [ ] Du har Modbus TCP aktiverat på värmepumpen

---

## 🚀 INSTALLATION - 7 ENKLA STEG

### STEG 1️⃣: Hitta värmepumpens IP-adress

**Problem:** "Jag vet inte värmepumpens IP-adress"

**Lösning 1 - Via WiFi/Router:**
1. Öppna din WiFi-router admin panel (ofta http://192.168.1.1)
2. Logga in med dina router-uppgifter
3. Gå till "Connected Devices" eller "DHCP Clients"
4. Hitta "Parafil" eller "värmepump" i listan
5. Notera IP-adressen (ofta något som 192.168.1.100)

**Lösning 2 - Via värmepumpens display:**
1. Gå till värmepumpens meny på panelen
2. Hitta "Network" eller "Nätverk"
3. Hitta "IP Address" eller "IP-adress"
4. Notera numret

**Lösning 3 - Via ping:**
```bash
# Windows PowerShell
ping värmepump

# Eller försök en IP-range
for ($i=100; $i -le 110; $i++) {
    ping -n 1 192.168.1.$i
}
```

---

### STEG 2️⃣: Ladda ner integrationsfilen

**Två alternativ:**

**Option A - Hämta ZIP-fil (enklast):**
1. Ladda ner: `VarmepumpModbusIntegration.zip`
2. Packa upp i C:\temp\ eller valfri mapp

**Option B - Kopiera individuella filer:**
1. Hämta endast: `home_assistant_modbus_config.yaml`

---

### STEG 3️⃣: Öppna och redigera YAML-filen

**Öppna filen:**
```
home_assistant_modbus_config.yaml
```

**Hitta denna rad:**
```yaml
modbus:
  - name: "värmepump_parafil"
    type: tcp
    host: 192.168.1.100  # ← DENNA RAD
    port: 502
```

**Ersätt 192.168.1.100 med din värmepumps IP:**
```yaml
host: 192.168.50.108  # Exempel från din setup
```

**Spara filen!**

---

### STEG 4️⃣: Kopiera YAML till Home Assistant

**Om du använder Home Assistant på dator:**
1. Öppna mappen: `C:\Users\<ditt_användarnamn>\.homeassistant\`
2. Öppna filen: `configuration.yaml`
3. Lägg till denna rad i slutet:
   ```yaml
   modbus: !include modbus.yaml
   ```
4. Spara filen
5. Kopiera `home_assistant_modbus_config.yaml` till samma mapp
6. Döp den till: `modbus.yaml`

**Om du använder Home Assistant OS/Docker:**
1. Gå till Home Assistant web interface
2. Gå till: Settings > System > Restart HA
3. Ladda ner filen
4. Via File editor:
   - Settings > Developer Tools > YAML > Create new file
   - Öppna `home_assistant_modbus_config.yaml`
   - Kopiera innehållet
   - Skapa ny fil: `/config/modbus.yaml`
   - Paste innehållet
   - Spara

---

### STEG 5️⃣: Ladda om Home Assistant

**Metod A - Ladda bara om Modbus (snabbar):**
1. Gå till: **Developer Tools** (ofta http://localhost:8123/developer-tools/)
2. Gå till: **YAML** tab
3. Klicka: **Modbus > Reload Modbus**
4. Vänta 10 sekunder

**Metod B - Starta om Home Assistant (säkrare):**
1. Gå till: **Settings > System > Restart Home Assistant**
2. Vänta 1-2 minuter

**Metod C - Via kommandorad:**
```bash
hass --config /path/to/config restart
```

---

### STEG 6️⃣: Verifiera att sensorer finns

**Gå till Developer Tools:**
1. Home Assistant > Developer Tools (eller http://localhost:8123/developer-tools/)
2. Gå till: **States** tab
3. I sökrutan, skriv: `vp_`
4. Du bör se:
   ```
   sensor.varmepump_brinevaxxlare_ingange_c
   sensor.varmepump_brinevaxxlare_utgange_c
   sensor.varmepump_utetemperatur_c
   sensor.varmepump_framledning_c
   ... och många fler
   ```

**Om du inte ser någon sensor:**
- Gå till: **Settings > System > Logs**
- Sök efter: "modbus" eller "värmepump"
- Se om det finns felmeddelanden
- Läs felsökningSektionen nedan

---

### STEG 7️⃣: Skapa en dashboard för att visa värdena

**I Home Assistant:**
1. Gå till: **Dashboard > Create new dashboard**
2. Namnge det: "Värmepump"
3. Klicka: **+ Add card**
4. Välj: **Entities**
5. Sök och välj:
   - `sensor.varmepump_brinevaxxlare_ingange_c`
   - `sensor.varmepump_brinevaxxlare_utgange_c`
   - `sensor.varmepump_framledning_c`
   - `sensor.varmepump_hetgas_temperatur_c`
   - Etc.
6. Spara och se temperaturerna live!

---

## 🧪 TESTA MED PYTHON (Rekommenderat FÖRE Home Assistant)

```bash
# 1. Installera Modbus-biblioteket
pip install pymodbus

# 2. Skapa en testfil (test_vp.py)
# Kopiera koden från PRAKTISKA_EXEMPEL.md

# 3. Kör testet
python test_vp.py

# Du bör se något såhär:
# ✓ Ansluten till värmepumpen
# 🌡️  BRINEVÄXLARE (Värmekälla)
# Ingång:          -3.5°C
# Utgång:          -1.2°C
# Differens:        2.3°C
# Status:          ✓ OK - Normal strömning
```

---

## 🐛 FELSÖKNING

### Problem 1: "Sensorer visar unknown"

**Steg 1 - Kontrollera IP-adress:**
```bash
ping 192.168.1.100
```
Om det misslyckas, är IP-adressen fel.

**Steg 2 - Kontrollera YAML-syntax:**
```bash
# Använd en YAML validator
# https://www.yamllint.com/
```
Kopiera innehållet av `modbus.yaml` och validera det.

**Steg 3 - Se Home Assistant logs:**
```
Settings > System > Logs
Sök efter "modbus" eller "värmepump"
```

**Steg 4 - Testa med Python:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 read-all
```

---

### Problem 2: "Connection refused" eller "Timeout"

**Möjliga orsaker:**
1. Värmepumpens IP-adress är fel
2. Värmepumpen är offline
3. Modbus TCP är inte aktiverat på värmepumpen
4. Porten 502 är blockerad

**Lösning:**
1. Verifiera värmepumpens IP-adress igen
2. Starta om värmepumpen
3. Kontrollera värmepumpens manuell för att aktivera Modbus TCP
4. Fråga din ISP/nätverksadministratör om port 502

---

### Problem 3: "Authentication failed"

**Modbus TCP använder INTE lösenord normalt.**

Om värmepumpen kräver autentisering:
- Värmepumpen kan vara konfigurerad speciellt
- Kontrollera värmepumpens manuell
- Fråga tillverkaren

---

### Problem 4: "Register 10 returns strange values"

**Möjligt problem:** Data-format eller scale-faktor

**Test:**
```bash
python heat_pump_modbus_client.py 192.168.1.100 read 10
```

**Förväntat:** Ett tal mellan -1250 och 1250 (motsvarar -125°C till 125°C)

**Om värdet är större (t.ex. 65000+):**
- Det är en unsigned int som måste konverteras
- Skriptet gör detta automatiskt

---

## ✅ VERIFIERINGSCHECKLIST

Efter installation, verifiera:

- [ ] Värmepumpens IP-adress är uppdaterad i modbus.yaml
- [ ] Home Assistant har startats om (eller Modbus laddats om)
- [ ] Minst 5 sensorer visar värden (inte "unknown")
- [ ] Värdena förändras var 30:e sekund (uppdateringsintervall)
- [ ] Brinetemperaturen är rimlig (-5 till 5°C normalt)
- [ ] Framledningstemperaturen är rimlig (35-55°C normalt)
- [ ] Python-testet visar samma värden som Home Assistant
- [ ] Du kan läsa värden med CLI-verktyget

---

## 📚 NÄSTA STEG

**Nu när det fungerar:**

1. ✅ Skapa en hemskärm/dashboard
2. ✅ Lägg till automatiseringar för varningar
3. ✅ Skapa loggning av temperaturhistorik
4. ✅ Integrera med andra Home Assistant-automations
5. ✅ Skapa grafer med historiska data

---

## 📞 BEHÖVER DU HJÄLP?

**Läs:**
- `README_INTEGRATION.md` - Detaljerad guide
- `QUICK_REFERENCE.md` - Snabbreferens för register
- `PRAKTISKA_EXEMPEL.md` - Kodexempel
- `integration_guide.html` - Interaktiv webguide

**Kontakta:**
- Home Assistant: https://www.home-assistant.io/
- Värmepumpens tillverkare: För Modbus TCP setup
- Python Modbus: https://pymodbus.readthedocs.io/

---

## 🎉 LYCKA TILL!

Du har nu allt du behöver. Integreringen är helt framme och färdig att använda!

**Börja här:**
1. Öppna `integration_guide.html` i webbläsaren
2. Följ stegen ovan
3. Njut av din värmepumpsöversikt! 🌡️

---

**Version:** 1.0  
**Senast uppdaterad:** 2026-11-26  
**För värmepump:** Parafil 2.21.02 KVP

# ✅ Installation Checklist

Använd denna checklista för att följa installationen steg-för-steg.

---

## 📋 Pre-Installation Checklist

- [ ] Jag har Home Assistant installerat och körande
- [ ] Jag har en värmepump integrerad i Home Assistant
- [ ] Jag har minst 1 rumstemperatursensor (3 rekommenderas)
- [ ] Jag har en utetemperatursensor eller väderintegration
- [ ] Jag vet hur jag hittar entity_id:er (Developer Tools → States)

---

## 🔍 Hitta dina Entity ID:er

### Värmepump
- [ ] Hittat entity_id: `climate._____________`
- [ ] Testad genom att öppna states
- [ ] Bekräftat att det är en climate-entitet

### Utetemperatur
- [ ] Hittat entity_id: `sensor._____________`
- [ ] Bekräftat att det är en temperatursensor
- [ ] Sensor ger rätt värde (inte ERROR)

### Rumstemperaturer (Min 1, Rekommenderat 3)
- [ ] Hittat entity_id #1: `sensor._____________` → Rumsnamn: _____________
- [ ] Hittat entity_id #2: `sensor._____________` → Rumsnamn: _____________
- [ ] Hittat entity_id #3: `sensor._____________` → Rumsnamn: _____________

### Styrbar Entitet (Valfritt för Autostyrning)
- [ ] Hittat entity_id: `number._____________`
- [ ] Testat att den är skrivbar (kan ändra värde)

---

## 📥 Installation av Filer

### Download/Kopiera
- [ ] Hämtad eller kopiat samtliga 8 integrationsfiler
- [ ] Filerna är:
  - [ ] `__init__.py`
  - [ ] `manifest.json`
  - [ ] `config_flow.py`
  - [ ] `climate.py`
  - [ ] `number.py`
  - [ ] `sensor.py`
  - [ ] `curve_optimizer.py`
  - [ ] `const.py`

### Placera i Rätt Folder
- [ ] Skapat mapp: `custom_components/heat_pump_curve_optimizer/`
- [ ] Kopiat alla 8 filer dit
- [ ] Verifierat att filstrukturen är korrekt:
  ```
  custom_components/
  └── heat_pump_curve_optimizer/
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

## 🔄 Starta Om Home Assistant

- [ ] Öppnat Settings → System → Restart Home Assistant
- [ ] Klickat "Restart"
- [ ] Väntat 2-5 minuter på omstart
- [ ] Verifierat att Home Assistant startat utan fel
- [ ] Kontrollerat Logs (Settings → System → Logs) - ingen error?

---

## ⚙️ Konfigurera Integrationen (GUI)

### Steg 1/4: Grundkonfiguration
- [ ] Öppnat Settings → Devices & Services → Integrations
- [ ] Klickat "Create Integration"
- [ ] Sökt efter "Heat Pump"
- [ ] Valt "Heat Pump Curve Optimizer"
- [ ] Fyllt i:
  - [ ] Namn: `_________________________`
  - [ ] Värmepump: `climate._________________________`
  - [ ] Utetemperatur: `sensor._________________________`
  - [ ] Måltemperatur: `21` °C (eller önskad)
- [ ] Klickat "NEXT"

### Steg 2/4: Rumsgivare
- [ ] Valt rumstemperaturgivare (minst 1):
  - [ ] `sensor._________________________`
  - [ ] `sensor._________________________`
  - [ ] `sensor._________________________`
- [ ] Fyllt i rumsnamn (valfritt): `_________________________`
- [ ] Klickat "NEXT"

### Steg 3/4: Styrentiteter
- [ ] Valt styrentiteter (valfritt):
  - [ ] `number._________________________`
  - [ ] `number._________________________` (valfritt)
- [ ] Satt Autostyrning:
  - [ ] OFF (Rekommenderat första)
  - [ ] ON (Senare när säker)
- [ ] Klickat "NEXT"

### Steg 4/4: Avancerat
- [ ] Satt Min tillopptemperatur: `30` °C
- [ ] Satt Max tillopptemperatur: `70` °C
- [ ] Valt Optimeringsläge: `balanced`
- [ ] Satt Uppdateringsintervall: `300` sekunder
- [ ] Klickat "CREATE"

---

## ✅ Verifiering

### Integration Skapad
- [ ] Integrationern syns i Settings → Devices & Services
- [ ] Namn: `Heat Pump Curve Optimizer`
- [ ] Status: OK/Aktiv

### Entiteter Skapade
Öppna Developer Tools → States och sök efter:
- [ ] `climate.heat_pump_curve` ← Hittat!
  - [ ] `current_temperature`: Visar något värde
  - [ ] `target_temperature`: Visar något värde
  - [ ] Attributes visas (outdoor_temperature, etc.)
- [ ] `number.heat_pump_comfort_factor` (valfritt) ← Hittat!
- [ ] `number.heat_pump_efficiency_factor` (valfritt) ← Hittat!
- [ ] `number.heat_pump_cop_target` (valfritt) ← Hittat!

### Data Uppdateras
- [ ] Väntat 5+ minuter
- [ ] `outdoor_temperature` visar rätt värde
- [ ] `room_temperatures` visar värdena från sensorer
- [ ] `recommended_supply_temp` visar ett värde mellan 30-70

---

## 🧪 Test 1: Manual Justering (Rekommenderat Första)

- [ ] Öppnat Climate entityn: `climate.heat_pump_curve`
- [ ] Ändrat target_temperature från 21 → 22°C
- [ ] Väntat ~30 sekunder
- [ ] Developer Tools → States → Sökt `heat_pump_curve`
- [ ] Verifierat att `recommended_supply_temp` ökade
  - [ ] Ja! Det fungerar ✅
  - [ ] Nej... Kolla logs för fel

---

## 🤖 Test 2: Autostyrning (Om Aktiverad)

**Endast om du aktiverade autostyrning i Steg 3/4:**

- [ ] Öppnat integrationens inställningar
- [ ] Redigerat för att aktivera autostyrning
- [ ] Sparat ändringar
- [ ] Väntat 2-3 minuter på omstart
- [ ] Developer Tools → Services
- [ ] Sökt efter din `number.*_setpoint` service
- [ ] Verifierat att den kan sättas (testa "Call Service")
- [ ] Värmepumpen justeras automatiskt

---

## 📊 Dashboard (Valfritt)

### Lägg Till Widget
- [ ] Öppnat Dashboard
- [ ] Klickat "Create Card"
- [ ] Valt "Thermostat"
- [ ] Valt: `climate.heat_pump_curve`
- [ ] Verifierat att det visas korrekt

### Visa Data
- [ ] Se current_temperature
- [ ] Se target_temperature
- [ ] Se rekommenderad supply temp i attribut

---

## 🤖 Automations (Valfritt)

### Nattläge
- [ ] Skapat automation:
  ```
  Trigger: Time 22:00
  Action: Set climate.heat_pump_curve target_temperature to 19
  ```
- [ ] Testat att den fungerar

### Kallväderboost
- [ ] Skapat automation:
  ```
  Trigger: Outdoor temp below -15
  Action: Set comfort_factor to 2
  ```
- [ ] Testat att den fungerar

---

## 🎉 Allt Klart!

- [ ] ✅ Integrationern är installerad
- [ ] ✅ Entiteter är skapade
- [ ] ✅ Data uppdateras
- [ ] ✅ Rekommendationer fungerar
- [ ] ✅ [VALFRITT] Autostyrning är aktiv
- [ ] ✅ [VALFRITT] Automations är skapade
- [ ] ✅ [VALFRITT] Dashboard är uppdaterat

---

## 🐛 Om Något Inte Fungerar

### Integrationern syns inte
1. [ ] Koperade alla 8 filer korrekt? Dubbelkolla!
2. [ ] Mappen heter `heat_pump_curve_optimizer`?
3. [ ] Restartat Home Assistant?
4. [ ] Se Home Assistant Logs för fel

### Entity hittas inte
1. [ ] Kopiat rätt entity_id från States?
2. [ ] Stava exakt rätt (case-sensitive)?
3. [ ] Sensorn rapporterar gyldig data?

### Ingen uppdatering
1. [ ] Väntade 5+ minuter?
2. [ ] Uppdateringsintervall satt till 300 sekunder?
3. [ ] Kontrollerat Logs för varningar?
4. [ ] Är sensorerna aktiva och rapporterar data?

### Styrning fungerar inte
1. [ ] Aktiverad autostyrning i Steg 3?
2. [ ] Vald rätt `number.*` entitet?
3. [ ] Kan entiteten ställas manuellt (testa i Services)?
4. [ ] Se Home Assistant Logs för fel

---

## 📞 Support

Om du behöver hjälp:

1. **Läs guider:** 
   - [QUICKSTART.md](./QUICKSTART.md)
   - [CONFIGURATION_GUIDE.md](./CONFIGURATION_GUIDE.md)

2. **Kontrollera Logs:**
   - Settings → System → Logs
   - Sök efter "heat_pump" eller "ERROR"

3. **Verifiera Entity_ID:**
   - Developer Tools → States
   - Sök efter och kopiera rätt ID

4. **Testa Manuellt:**
   - Ändra target_temperature
   - Se om recommended_supply_temp ändras

---

## ✨ Lycka Till! 🚀

Du har nu en fungerande värmepumpkurvooptimering!

**Nästa steg:**
- 🌙 Lägg till nattläge automation
- 🏠 Integrera med hemstatus
- 📊 Skapa dashboard
- ⚙️ Fine-tune inställningar

**Kom ihåg:** Börja alltid med **Rekommendationsläge** (autostyrning OFF) för testning!

---

**Version:** 1.0.0  
**Senast uppdaterad:** 2024-11-27

Hej då och lycka till! 🎉

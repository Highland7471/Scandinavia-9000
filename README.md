# Scandinavia-9000 🌍

Hemautomation och IoT-integreringar för nordisk hemmiljö.

## 📦 Innehål

### 🌡️ Värmepump Modbus Integration
Komplett Modbus TCP-integration för värmepumpen **Parafil 2.21.02 KVP**.

**Mapp:** `integrations/heat_pump_modbus/`

**Vad ingår:**
- ✅ **Konfiguration för Home Assistant** (2 versioner - enkel & avancerad)
- ✅ **Python CLI-verktyg** för direkttestning mot värmepumpen
- ✅ **113 mappade Modbus-parametrar** från värmepumpens Excel-dokumentation
- ✅ **47 temperatursensorer** och övervakningsdata
- ✅ **Komplett dokumentation** med steg-för-steg guider
- ✅ **Praktiska kodexempel** för automations och dashboards

**Snabbstart:**
```bash
cd integrations/heat_pump_modbus
# Läs README.md för installations-instruktioner
```

---

## 🚀 Installation

### Värmepump Modbus Integration

1. **Navigera till integrationsmappen:**
   ```bash
   cd integrations/heat_pump_modbus
   ```

2. **Läs dokumentationen:**
   - Öppna `README.md` för översikt
   - Öppna `docs/STEG_FOR_STEG_GUIDE.md` för installation
   - Öppna `docs/integration_guide.html` i webbläsare för interaktiv guide

3. **Kopiera konfigurationen till Home Assistant:**
   ```bash
   cp config/home_assistant_modbus_config.yaml ~/.homeassistant/modbus.yaml
   ```

4. **Uppdatera värmepumpens IP-adress** i `modbus.yaml`

5. **Ladda om Home Assistant** och verifiera sensorer

---

## 📚 Dokumentation

### Värmepump Modbus Integration

```
integrations/heat_pump_modbus/
├── README.md                           # Huvuddokumentation
├── docs/
│   ├── STEG_FOR_STEG_GUIDE.md         # Installations-guide
│   ├── README_INTEGRATION.md          # Detaljerad användarguide
│   ├── QUICK_REFERENCE.md             # Snabbreferens för register
│   ├── PRAKTISKA_EXEMPEL.md           # Kodexempel
│   └── integration_guide.html         # Interaktiv webguide
├── config/
│   ├── home_assistant_modbus_config.yaml         # Enkel konfiguration ⭐
│   └── home_assistant_modbus_advanced.yaml       # Avancerad konfiguration
├── tools/
│   ├── heat_pump_modbus_client.py     # Python CLI-verktyg
│   ├── extract_params.py              # Parameter-extractor
│   └── analyze_all_params.py          # Parameter-analyzer
└── data/
    ├── heat_pump_params.json          # Alla 113 parametrar
    └── all_heat_pump_params.json      # Utökad parameterdata
```

---

## 🛠️ Verktyg

### Python CLI för värmepump

```bash
# Installera Modbus-bibliotek
pip install pymodbus

# Läs alla temperaturer
python tools/heat_pump_modbus_client.py 192.168.1.100 read-all

# Läs status-flaggor
python tools/heat_pump_modbus_client.py 192.168.1.100 read-status

# Sök efter parameter
python tools/heat_pump_modbus_client.py 192.168.1.100 search BRINE

# Läs specifikt register
python tools/heat_pump_modbus_client.py 192.168.1.100 read 10

# Skriv värde till register
python tools/heat_pump_modbus_client.py 192.168.1.100 write 100 500
```

---

## 📊 Värmepump Parametrar

**Totalt:** 113 parametrar från Parafil 2.21.02 KVP

**Kategorier:**
- 🌡️ **47 temperatursensorer** (Brine, framledning, varmvatten, etc.)
- ⚙️ **66 status och inställningsparametrar** (Driftskontroll, alarmkoder, etc.)

**Viktiga register:**
| Register | Funktion | Normal intervall |
|----------|----------|-----------------|
| 10 | Brineväxlare ingång | -5 till 5°C |
| 20 | Framledning | 35 till 55°C |
| 36 | Hetgas (kompressor) | 50 till 80°C |

Fullständig referens i `docs/QUICK_REFERENCE.md`

---

## 🔥 Funktioner

### Home Assistant Integration

✅ Läsning av alla 47 temperaturer i realtid  
✅ Statusövervakning och alarmkoder  
✅ Automatiska varningar vid anomalier  
✅ Template-sensorer för effektivitetsberäkningar  
✅ Support för historiska data och grafer  
✅ Möjlighet att skriva vissa parametrar (avancerad)  

### Python-verktyget

✅ Direkt kommunikation med värmepumpen via Modbus TCP  
✅ Testning innan Home Assistant-installation  
✅ Debug och felsökning av register  
✅ Skrivning av värmepumpsinställningar (med försiktighet)  

---

## ⚠️ Viktiga Säkerhetshänsyn

🔴 **ALLTID uppdatera värmepumpens IP-adress innan installation!**  
🔴 **ALDRIG ändra värmepumpsinställningar utan att läsa manualen!**  
🔴 **ALLTID testa först med Python-verktyget!**  
🔴 Felaktig modifiering kan **skada värmepumpen** och **bryta garantin**  

---

## 🤝 Bidra

Vill du bidra med förbättringar eller ny integrationsdata?

1. Forka repositoryt
2. Skapa en feature-branch (`git checkout -b feature/min-forbattring`)
3. Committex dina ändringar (`git commit -am 'Lägg till förbättring'`)
4. Push till branchen (`git push origin feature/min-forbattring`)
5. Öppna en Pull Request

---

## 📄 Licens

MIT License - Se [LICENSE](LICENSE) för detaljer

---

## 📞 Support

**För värmepump-integreringen:**
- 📖 Läs `integrations/heat_pump_modbus/docs/`
- 🐛 Se felsökningssektionen i `README_INTEGRATION.md`
- 🔗 GitHub Issues för bugs och feature requests

**Externa resurser:**
- [Home Assistant Modbus Integration](https://www.home-assistant.io/integrations/modbus/)
- [Pymodbus Library](https://pymodbus.readthedocs.io/)
- [Parafil Värmepump](https://www.parafil.se/)

---

## 📈 Versionshistorik

### v1.0 (2026-11-26)
- 🎉 Initial release med värmepump Modbus-integration
- 113 mappade parametrar
- Home Assistant YAML-konfiguration
- Python CLI-verktyg
- Komplett dokumentation

---

**Scandinavia-9000** - Hemautomation för Norden 🌍

---

*Senast uppdaterad: 2026-11-26*

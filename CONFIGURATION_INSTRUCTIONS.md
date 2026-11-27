# 🔧 Så här konfigurerar du rumsensorer

## ✨ NYT! Options Flow (Enklast)

Efter att integrationet är installerat och startat, kan du uppdatera inställningarna direkt från HA utan att göra om hela konfigurationen:

### Via Home Assistant UI:

1. 🏠 Öppna **Home Assistant**
2. ⚙️ Gå till **Settings → Devices & Services**
3. 🔎 Sök efter **"Heat Pump Curve Optimizer"**
4. 🖱️ Klicka på **"Configure"** (den vita knappen)

Då får du en form med **dropdownlistor** för:
- ✅ **Värmepump/Termostat** (vilken värmepump vill du optimera?)
- ✅ **Uttemperatursensor** (väder/SMHI-sensor)
- ✅ **Rumsensorer** (håll Ctrl+click för att välja flera)
- ✅ **Styrda entiteter** (vilka number/climate-entiteter ska kurvan styra?)
- ✅ **Avancerade inställningar** (temp-gränser, optimeringsläge, uppdateringsintervall)

---

## 📋 Dina tillgängliga enheter

### 🌡️ **Termostater** (värmepumpar/värme):
- termostat Hall
- termostat Vardagsrum norr
- termostat TV rum
- termostat Syrum
- termostat Sovrum
- Fläktkonvektor kök
- termostat Vardagsrum söder
- termostat Christer
- VP_radiator_stopp-clim (värmepump)

### 🌡️ **Sensorer du kan välja** (temperature-domänen):
Integrationet söker automatiskt efter alla sensorer med device_class="temperature".
Du kan välja vilka som helst från dropdownlistan!

### 📍 **Rum/områden du har**:
- Hall
- Christers rum
- Sovrum
- Syrum
- Clara
- Tvättsbåda
- Vardagsrum
- Kök
- Utomhus
- Och andra...

---

## 🎯 Exempel-setup

```
Värmepump:          VP_radiator_stopp-clim
                    eller termostat Hall

Uttemperatur:       sensor från weather.hem
                    eller SMHI-integration

Rumsensorer:        Välj 3-5 stycken från dina termostat/sensorer
                    t.ex:
                    - termostat Vardagsrum söder (för söder)
                    - termostat Sovrum (för sömn)
                    - termostat Kök (för aktivitet)

Styrda entiteter:   number.heat_pump_target_temperature
                    eller climate.värmepumpens_entity
                    
Optimeringsläge:    "balanced" (för både komfort och effektivitet)
```

---

## 💡 Tips

1. **Välj rätt värmepump**: Se till att det är en climate-entitet med device_class="heat_pump"
2. **Minst 3 sensorer**: Ju fler rumsensorer, desto bättre kurv-optimering
3. **Auto-kontroll**: Låt integrationet själv justera värmepumpens kurva
4. **Uppdateringsintervall**: 300 sekunder (5 min) är en bra start

---

## ❓ Frågor?

- Se dina sensorer i **Developer Tools → States** i HA
- Filtrera på `sensor.` eller `climate.` för att hitta entiteter
- Kopiera entity_id:t från States-vyn

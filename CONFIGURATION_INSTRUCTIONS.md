# Konfigurera Scandinavia 9000

Kurvoptimeraren ger endast rekommendationer. Den ändrar inte automatiskt
värmepumpens inställningar eller termostater. Direkt Modbus är valbart och
bevarar den manuella inställningen av radiatorstopp. Den fungerar även med andra värmepumpar som
använder reglersystemet CCVPRO 2 System 1, förutsatt att nödvändiga temperaturer,
kurvvärden och termostatdata finns som entiteter i Home Assistant.

Dashboardkorten och värmepumpsbilden följer med integrationens uppdateringar.
I lagringsläge registreras de fem kortresurserna automatiskt och en befintlig
`/local/varmekurva-card.js` ersätts. Om resurserna hanteras i YAML registreras
JavaScript-modulerna `/heat_pump_curve_optimizer/varmekurva-card.js`,
`/heat_pump_curve_optimizer/varmekurva-controls-card.js`,
`/heat_pump_curve_optimizer/alarm-card.js`,
`/heat_pump_curve_optimizer/runtime-card.js` och
`/heat_pump_curve_optimizer/heat-pump-card.js` där i stället.
Värmepumpsbilden serveras automatiskt på
`/heat_pump_curve_optimizer/heat-pump-diagram.jpg`.
Ladda om webbläsaren efter installation eller uppdatering.

### Värmepumpsschema

Lägg till kortet på valfri dashboardvy för att visa värmepumpsbilden med de
aktuella driftvärdena och statusindikatorerna. Pumppilarna följer
riktningen i schemat och är gröna vid drift, grå när pumpen står stilla.
Kompressorns indikator har en bredare pil med rundad bakkant. Elpatronens
bakgrund är grön vid drift, behåller bildens ljusgrå färg när den är av och
blir gulorange när dess status är okänd. Växelventilens nedre triangel är
grön när den är på och den övre när den är av; vid okänd status är ingen
triangel grön:

```yaml
type: custom:scandinavia-heat-pump-card
```

1. Öppna **Inställningar → Enheter och tjänster** i Home Assistant.
2. Lägg till **Scandinavia 9000**, eller välj **Konfigurera** för en
   befintlig installation.
3. Välj minst en rumstermostat. Varje termostat måste ha aktuell temperatur och
   sitt eget börvärde i °C.
4. Välj sensorer för utetemperatur, faktisk framledningstemperatur, aktuell
   aktuellt kurvvärde vid 0 °C utomhus och värmekurvans rumsnivå. Temperaturerna måste
   anges i °C. `VP_VS1_KURVA_LUTNING` anger framledningens börvärde vid 0 °C
   utomhus och påverkar kurvans form. `VP_VS1_KURVA_RUM_NIVA`
   parallellförskjuter kurvan och anger även önskad rumstemperatur när rumsgivare
   används.
5. Termostaternas `hvac_action` i Home Assistant används som återkoppling:
   `idle` betyder inaktiv och `heating` betyder värmer. Ventilöppningssensor
   behövs inte. En termostat räknas med om temperatur, eget börvärde, status
   och värmehistorik för det valda intervallet finns. Rum som saknar tillförlitliga värden
   utesluts var för sig.
6. Ställ in beräkningsintervallet. Standard är 48 timmar (varannan dag), med
   val mellan 24, 48 och 72 timmar. En beräkning görs direkt vid uppstart och
   därefter enligt valt intervall. Värden läses vid varje beräkning och
   rekommendationen ligger kvar mellan beräkningarna. Samma intervall styr
   hur långt tillbaka värmehistoriken beräknas.
7. Ställ in temperaturgränsen för övriga rum. Standard är 2 °C och den kan
   ändras mellan 0,5 och 5 °C i steg om 0,5 °C. Den stoppar en sänkning om ett
   annat giltigt rum ligger längre under sitt börvärde än gränsen.

Integrationen mäter hur stor del av det valda intervallet varje termostat
har haft status `heating`. Rummet med högst värmeandel prioriteras. Om det
rummet är mer än 0,5 °C under sitt mål höjs kurvvärdet vid 0 °C ett steg. Om
det är mer än 0,5 °C över sitt mål sänks värdet ett steg. När temperaturen
ligger inom ±0,5 °C sänks värdet om termostaten värmt mindre än 90 % av tiden;
annars behålls det. En annan giltig termostat hindrar en sänkning om dess rum
ligger mer än den inställda temperaturgränsen under målet.

Vid uppstart importeras tillgänglig termostathistorik från Home Assistant
Recorder. Integrationens sparade historik används som reserv. Rekommendationer
är otillgängliga tills en termostat har komplett, giltig historik för det valda
intervallet. Integrationen sparar upp till 72 timmar; när intervallet ökas kan
det behövas mer tid innan tillräcklig historik finns. Avbrott på högst fem
minuter utesluts från både värmetid och uppmätt tid utan att den tidigare
historiken kastas bort. Värmeandelen beräknas på den uppmätta tiden. Efter ett
längre avbrott krävs ett nytt komplett intervall.
Statusens attribut visar
prioriterat rum, uppmätt värmeandel, indata och orsaker till att rum uteslutits.
Ute-, framlednings- och rumsnivåtemperatur visas som diagnostik.
Rummens värmetider och procent uppdateras varje timme. Styrande rum och
kurvrekommendation ändras först vid nästa rekommendationsberäkning. Attributet
`priority_heating_fraction` visar andelen som användes för rekommendationen;
`issues` beskriver dess indata. `rooms` och historikens täckning innehåller de
senast uppdaterade värdena.

### Manuella knäckpunkter

Med direkt Modbus kan ett separat kort läggas till:

```yaml
type: custom:varmekurva-breakpoints-card
```

Kortet visar justeringen vid −30, −20, −10, 0, +6 och +12 °C utomhus. Varje
punkt sparas separat och återläses från pumpen. Tillåtna värden är −5 till
+5 °C i steg om 0,1 °C: intervallet följer manualen och steget registerskalan.
Att registren är skrivbara och hur pumpen interpolerar mellan punkterna är ännu
inte verifierat på en fysisk värmepump. Kortet ändrar inte diagrammets kurvor
eller rekommendationen och skriver inget förrän du trycker på **Spara**.

Äldre konfigurationer behöver kompletteras med de nya valen under
**Konfigurera**. Gamla inställningar för automatisk styrning används inte.

## Steg 1: flytta värmepumpens Modbus från YAML

Detta gäller den befintliga CCVPRO 2-profilen, inte valfria andra pumpars register.
Elmätarens anslutning **Värmepump-el** ska ligga kvar i YAML.

1. Installera integrationens nya version men lämna **Använd direkt Modbus TCP**
   avstängt tills övergången görs. Befintliga installationer ändras inte automatiskt.
2. Spara en säkerhetskopia av din YAML. Kontrollera vilka VP-entiteter som
   används av integrationen, automationer, skript, hjälpare och dashboards.
   Notera eventuella namnbyten som gjorts sedan den ursprungliga YAML-konfigurationen.
3. Ta bort endast anslutningen **Varmepump** under `modbus:`, inklusive dess
   `climates`, `sensors` och `binary_sensors`. Behåll `modbus:` och den separata
   elmätaranslutningen. Ta inte bort andra inställningar eller referenser till VP-entiteterna.
4. Kontrollera Home Assistants konfiguration och starta om. Detta stoppar den
   gamla anslutningen innan integrationens anslutning aktiveras.
5. Öppna **Scandinavia 9000 → Konfigurera**. Aktivera **Använd direkt Modbus TCP**,
   ange värmepumpens befintliga IP-adress, port **502** och enhetsadress **127**.
   Behåll redan valda sensorer om deras ID:n motsvarar de flyttade entiteterna.
   Vid en ny installation kan de fyra sensorvalen lämnas tomma i direktläge:
   utetemperatur, framledning, lutning och rumsnivå får då sina ursprungliga VP-ID:n.
6. Kontrollera de **24 sensorerna**, **11 drift-/larmflaggorna** och
   `climate.vp_radiator_stopp_clim`. Jämför värden, enheter och entity-ID:n med
   de gamla. Kontrollera att dashboards, historik, hjälpare, automationer och
   kurvoptimerarens indata fungerar utan extra `_2`-entiteter. Om ID:n skiljer
   sig, lös konflikten via entitetsregistret och uppdatera berörda referenser
   innan manuell styrning används. Radera inte registerposter för att tvinga namn.

Temperaturerna läses som signerade 16-bitarsvärden; drifttids-/starträknarna är
osignerade 32-bitarsvärden utan ordväxling. Samma adresser, skalningar, enheter
och tillståndsklasser används som i den gamla YAML-konfigurationen.
Avläsningsintervallet är cirka 60 sekunder, även för `binary_sensor.vp_cp`.
Registerfel gör den berörda entiteten
otillgänglig och loggas; ett kommunikationsavbrott gör pumpentiteterna otillgängliga.

Lägg till `custom:scandinavia-runtime-card` för att visa drifttider, totalt
antal kompressorstarter samt dagens starter och drifttid sedan midnatt i Home
Assistants tidszon. Genomsnitt per start beräknas som dygnets drifttid delat
med antalet starter; utan starter visas inget genomsnitt. Pumpens drifttidsräknare
har en timmes upplösning, och drift över midnatt påverkar genomsnittet.
Dygnsvärden kräver Recorder-historik med giltiga värden vid midnatt. Saknas
historiken eller aktuella värden, eller om en räknare återställts, visas
dygnsvärdet som otillgängligt.

Radiatorstopp visar samma börvärde som både aktuell temperatur och måltemperatur,
precis som tidigare. En **manuell** temperaturändring mellan 10 och 25 °C skriver
till holding-register **603** med funktion **16** och verifierar svaret genom
återläsning. Den här radiatorstoppfunktionen skriver inga andra register.
Kurvrekommendationerna ändrar aldrig värmepumpen automatiskt.

### Separat larmkort

Lägg till `custom:scandinavia-alarm-card` på valfri dashboard. Kortet visar
summalarm A–E som färgade indikeringar samt aktiva eller okända enskilda larm.
Om ett summalarms status är okänd visas även en varning:

```yaml
type: custom:scandinavia-alarm-card
```

Direkt Modbus läser 109 enskilda larm som diskreta ingångar i fyra block var
60:e sekund. Larm för fjärrvärme, sol, kyla och köldbärare/kalla sidan är
uteslutna för alla användare. Blocken kan innehålla dessa adresser, men bitarna
ignoreras. Tidigare larmentiteter kan ligga kvar som otillgängliga i
entitetsregistret; de tas inte bort automatiskt.
Misslyckade avläsningar visas som okända, inte som larmfria. Vissa larm gäller
endast tillvalsutrustning. Aktiva larm visas i rött med den registrerade
starttiden när den är känd. De fem senaste återgångarna visas i grönt med tid
för återgången; de tio senaste sparas beständigt i Home Assistant. Vid uppstart
importeras tillgänglig Recorder-historik upp till 365 dagar, begränsad av
Recorder-inställningarna. Vid kommunikationsavbrott är larmstatus okänd och
återgångar under avbrottet kan inte tidsbestämmas. Tiderna är när ändringen
observerades av integrationen, inte nödvändigtvis när den inträffade i pumpen.
Kortet kan inte kvittera eller återställa larm. De enskilda larmens avläsning
är testad med simulator men ännu inte verifierad mot en fysisk värmepump.

När direkt Modbus är aktiverat kan du lägga till ett separat kort av typen
`custom:varmekurva-controls-card` på valfri dashboardvy. Det visar två manuella reglage:

```yaml
type: custom:varmekurva-controls-card
```

- **Kurvlutning** (register **805**): 30–50, steg om 1. Intervallet följer
  manualens riktvärden, men är inte en tillverkarverifierad hårdvarugräns.
- **Rumsnivå / parallellförskjutning** (register **801**): 15–25 °C, steg om
  0,1 °C. Detta är integrationens valda skyddsintervall.

Ange värdet och tryck **Spara** för att skriva det. Skrivningen använder
Modbus-funktion 16 och måste bekräftas med en återläsning innan kortet visar
att ändringen sparats. Om registret saknar ett aktuellt, bekräftat värde stoppas
skrivningen; ett uteblivet eller avvikande återläsvärde visas som fel. Varken
kurvan eller knäckpunkterna justeras automatiskt; knäckpunkterna är inte
skrivbara via dessa reglage.

### Återgång

Stäng av direkt Modbus, återställ den säkerhetskopierade **Varmepump**-anslutningen
i YAML, kontrollera konfigurationen och starta om. Nya registerposter kan reservera
de tidigare ID:na; lös vid behov namnkonflikter via Home Assistants
entitetsregister och kontrollera alla referenser igen. Ändra aldrig `.storage` direkt.

Manualen för CCVPRO 2 och SCA9007–9014 finns under
[tekniska referenser](docs/reference-materials.md).

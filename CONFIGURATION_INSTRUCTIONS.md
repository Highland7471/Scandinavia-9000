# Konfigurera Scandinavia 9000

Integrationen ger endast rekommendationer. Den ändrar inte värmepumpens
inställningar eller termostater. Den fungerar även med andra värmepumpar som
använder reglersystemet CCVPRO 2 System 1, förutsatt att nödvändiga temperaturer,
kurvvärden och termostatdata finns som entiteter i Home Assistant.

Kortet följer med integrationens uppdateringar. I lagringsläge registreras
kortets resurs automatiskt och en befintlig `/local/varmekurva-card.js` ersätts.
Om resurserna hanteras i YAML registreras JavaScript-modulen
`/heat_pump_curve_optimizer/varmekurva-card.js` där i stället. Ladda om
webbläsaren efter installation eller uppdatering.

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

Äldre konfigurationer behöver kompletteras med de nya valen under
**Konfigurera**. Gamla inställningar för automatisk styrning används inte.

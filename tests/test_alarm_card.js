const assert = require("node:assert/strict");
const test = require("node:test");
global.HTMLElement = class {
  attachShadow() {
    const nodes = {
      "#summary": { replaceChildren(child) { this.child = child; } },
      "#summary-status": {},
      "#alarms": {},
      "#history": {},
    };
    this.shadowRoot = { querySelector: (selector) => nodes[selector] };
  }
};
let summaryConfig;
const summaryCard = {};
global.window = {
  customCards: [],
  loadCardHelpers: async () => ({
    createCardElement: (config) => { summaryConfig = config; return summaryCard; },
  }),
};
let Card;
global.customElements = { define: (_name, card) => { Card = card; } };
require("../custom_components/heat_pump_curve_optimizer/alarm-card.js");
test("summary indicators and individual alarms", async () => {
  assert.equal(window.customCards[0].type, "scandinavia-alarm-card");
  const card = new Card();
  card.setConfig({});
  assert.doesNotMatch(card.shadowRoot.innerHTML, /Enskilda larm kan gälla utrustning som inte är installerad/);
  const alarm = (state, category, address, name) => ({
    state, attributes: { scandinavia_alarm: true, alarm_category: category, alarm_address: address, friendly_name: name },
  });
  card.hass = { states: {
    "binary_sensor.vp_summa_a_larm": { state: "on" },
    "binary_sensor.vp_summa_b_larm": { state: "off" },
    "binary_sensor.vp_larm_101": alarm("on", "A", 101, "Aktivt larm"),
    "binary_sensor.vp_larm_102": alarm("off", "B", 102, "Inaktivt larm"),
    "binary_sensor.vp_larm_103": alarm("unavailable", "B", 103, "Okänt larm"),
  } };
  await new Promise(setImmediate);
  assert.equal(summaryConfig.type, "glance");
  assert.equal(summaryConfig.show_state, false);
  assert.equal(summaryConfig.state_color, true);
  assert.deepEqual(summaryConfig.entities.map((entity) => entity.entity), [
    "binary_sensor.vp_summa_a_larm", "binary_sensor.vp_summa_b_larm",
    "binary_sensor.vp_summa_c_larm", "binary_sensor.vp_summa_d_larm",
    "binary_sensor.vp_summa_e_larm",
  ]);
  assert.equal(card.shadowRoot.querySelector("#summary").child, summaryCard);
  assert.equal(summaryCard.hass, card._hass);
  const summaryStatus = card.shadowRoot.querySelector("#summary-status");
  assert.equal(summaryStatus.textContent, "Okänd status för summalarm: C, D, E.");
  const alarms = card.shadowRoot.querySelector("#alarms");
  assert.match(alarms.innerHTML, /Aktivt larm — Aktivt/);
  assert.match(alarms.innerHTML, /Okänt larm — Okänt/);
  assert.doesNotMatch(alarms.innerHTML, /Inaktivt larm/);
  const summaries = Object.fromEntries(summaryConfig.entities.map(({ entity }) => [entity, { state: "off" }]));
  card.hass = { states: summaries };
  assert.equal(summaryStatus.textContent, "");
  summaries["binary_sensor.vp_summa_a_larm"] = { state: "unavailable" };
  summaries["binary_sensor.vp_summa_b_larm"] = { state: "unknown" };
  card.hass = { states: summaries };
  assert.equal(summaryStatus.textContent, "Okänd status för summalarm: A, B.");
  card.hass = { states: {
    "binary_sensor.vp_larm_205": { state: "unavailable", attributes: { friendly_name: "Givare ute flakt avbrott" } },
    "binary_sensor.vp_larm_201": { state: "unavailable", attributes: { friendly_name: "Givare brine in avbrott" } },
  } };
  assert.match(alarms.innerHTML, /Okänd kategori: Givare ute flakt avbrott — Okänt/);
  assert.doesNotMatch(alarms.innerHTML, /Givare brine in avbrott/);
  assert.doesNotMatch(alarms.innerHTML, /enskilda larm saknas/);
  card.hass = { states: {} };
  assert.doesNotMatch(alarms.innerHTML, /enskilda larm saknas/);
  assert.doesNotMatch(alarms.innerHTML, /Inga aktiva eller okända enskilda larm/);
  const excluded = new Set([
    105, 106, 107, 118, 161, 167, 171, 172, 173, 201, 202, 203, 204,
    225, 226, 227, 228, 229, 230, 253, 254, 255, 256, 257, 258, 265, 266,
  ]);
  const addresses = [
    ...Array.from({ length: 21 }, (_, i) => i + 101),
    ...Array.from({ length: 19 }, (_, i) => i + 160),
    ...Array.from({ length: 96 }, (_, i) => i + 201),
  ].filter((address) => !excluded.has(address));
  const complete = Object.fromEntries(addresses.map((address) => [
    `binary_sensor.alarm_${address}`, alarm("off", "A", address, `Larm ${address}`),
  ]));
  card.hass = { states: complete };
  assert.match(alarms.innerHTML, /Inga aktiva eller okända enskilda larm/);
  delete complete["binary_sensor.alarm_101"];
  card.hass = { states: complete };
  assert.doesNotMatch(alarms.innerHTML, /enskilda larm saknas/);
  assert.doesNotMatch(alarms.innerHTML, /Inga aktiva eller okända enskilda larm/);
  assert.equal(summaryCard.hass, card._hass);
});

test("active and five most recent cleared alarms show timestamps and safe names", async () => {
  const card = new Card();
  card.setConfig({});
  const events = Array.from({ length: 10 }, (_, index) => ({
    address: 101 + index, category: "B", name: index === 0 ? "<larm>" : `Larm ${index}`,
    cleared: `2026-12-${String(12 - index).padStart(2, "0")}T10:00:00+00:00`,
  }));
  card.hass = { config: { time_zone: "Europe/Stockholm" }, states: {
    "binary_sensor.vp_larm_101": {
      state: "on", attributes: {
        scandinavia_alarm: true, alarm_address: 101, alarm_category: "B", friendly_name: "Aktivt",
      },
    },
    "sensor.larmhistorik": { attributes: {
      scandinavia_alarm_history: true, active: { 101: "2026-12-13T10:00:00+00:00" }, recent: events,
    } },
  } };
  await new Promise(setImmediate);
  const active = card.shadowRoot.querySelector("#alarms").innerHTML;
  const history = card.shadowRoot.querySelector("#history").innerHTML;
  assert.match(active, /class="active".*Aktivt — Registrerat: 2026-12-13 11:00/);
  assert.match(history, /class="cleared".*&lt;larm&gt; — Återgått: 2026-12-12 11:00/);
  assert.equal((history.match(/class="cleared"/g) || []).length, 5);
  assert.doesNotMatch(history, /Larm 5/);
  card._hass.states["sensor.larmhistorik"].attributes.active[101] = null;
  card.hass = card._hass;
  assert.match(card.shadowRoot.querySelector("#alarms").innerHTML, /tidpunkt okänd/);
  card._hass.states["sensor.annan_larmhistorik"] = {
    attributes: { scandinavia_alarm_history: true, active: { 101: "2026-12-13T10:00:00Z" }, recent: [] },
  };
  card.hass = card._hass;
  assert.match(card.shadowRoot.querySelector("#history").innerHTML, /Flera larmhistoriker/);
  assert.match(card.shadowRoot.querySelector("#alarms").innerHTML, /tidpunkt okänd/);
});

test("summary helper errors are visible", async () => {
  const original = window.loadCardHelpers;
  const originalError = console.error;
  let logged = false;
  window.loadCardHelpers = async () => { throw new Error("helper unavailable"); };
  console.error = () => { logged = true; };
  try {
    const card = new Card();
    card.setConfig({});
    await new Promise(setImmediate);
    assert.equal(card.shadowRoot.querySelector("#summary").textContent, "Kunde inte ladda summalarmens indikeringar.");
    assert.equal(logged, true);
  } finally {
    window.loadCardHelpers = original;
    console.error = originalError;
  }
});

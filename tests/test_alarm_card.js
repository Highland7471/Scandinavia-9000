const assert = require("node:assert/strict");
global.HTMLElement = class {
  attachShadow() { this.shadowRoot = {}; }
};
global.window = { customCards: [] };
let Card;
global.customElements = { define: (_name, card) => { Card = card; } };
require("../custom_components/heat_pump_curve_optimizer/alarm-card.js");
assert.equal(window.customCards[0].type, "scandinavia-alarm-card");
const card = new Card();
card.setConfig({});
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
assert.match(card.shadowRoot.innerHTML, /Summalarm A: <strong>Aktivt/);
assert.match(card.shadowRoot.innerHTML, /Summalarm B: <strong>Inaktivt/);
assert.match(card.shadowRoot.innerHTML, /Summalarm C: <strong>Okänt/);
assert.match(card.shadowRoot.innerHTML, /Aktivt larm — Aktivt/);
assert.match(card.shadowRoot.innerHTML, /Okänt larm — Okänt/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Inaktivt larm/);
card.hass = { states: {
  "binary_sensor.vp_larm_205": { state: "unavailable", attributes: { friendly_name: "Givare ute flakt avbrott" } },
  "binary_sensor.vp_larm_201": { state: "unavailable", attributes: { friendly_name: "Givare brine in avbrott" } },
} };
assert.match(card.shadowRoot.innerHTML, /Okänd kategori: Givare ute flakt avbrott — Okänt/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Givare brine in avbrott/);
assert.match(card.shadowRoot.innerHTML, /108 enskilda larm saknas och har okänd status/);
card.hass = { states: {} };
assert.match(card.shadowRoot.innerHTML, /109 enskilda larm saknas och har okänd status/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);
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
assert.match(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);
delete complete["binary_sensor.alarm_101"];
card.hass = { states: complete };
assert.match(card.shadowRoot.innerHTML, /1 enskilda larm saknas och har okänd status/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);

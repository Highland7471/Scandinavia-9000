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
card.hass = { states: {} };
assert.match(card.shadowRoot.innerHTML, /136 enskilda larm saknas och har okänd status/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);
const complete = Object.fromEntries(Array.from({ length: 136 }, (_, address) => [
  `binary_sensor.alarm_${address}`, alarm("off", "A", address, `Larm ${address}`),
]));
card.hass = { states: complete };
assert.match(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);
delete complete["binary_sensor.alarm_0"];
card.hass = { states: complete };
assert.match(card.shadowRoot.innerHTML, /1 enskilda larm saknas och har okänd status/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Inga aktiva eller okända enskilda larm/);

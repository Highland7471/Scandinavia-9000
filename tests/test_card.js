const assert = require("node:assert/strict");

global.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = { querySelectorAll: () => [] };
  }
};
let Card;
global.customElements = { define: (_name, card) => { Card = card; } };
require("../custom_components/heat_pump_curve_optimizer/varmekurva-card.js");

const card = new Card();
card.setConfig({
  lutning: "sensor.slope", niva: "sensor.level", ute: "sensor.outdoor",
  tank: "sensor.tank", borvarde: "sensor.target", radiatorstopp: "climate.stop",
  status: "sensor.status",
});
const states = {
  "sensor.slope": { state: "40" }, "sensor.level": { state: "20" },
  "sensor.outdoor": { state: "0" }, "sensor.tank": { state: "30" },
  "sensor.target": { state: "35" }, "climate.stop": { attributes: { temperature: 20 } },
  "sensor.status": { attributes: {
    priority_room: "climate.room",
    rooms: { "climate.room": { heating_fraction: 0.5 } },
    heating_history_window_hours: 24,
  } },
};
card.hass = { states };
assert.match(card.shadowRoot.innerHTML, /Värmeläge senaste 24 h: 50,0 %/);
states["sensor.status"].attributes.heating_history_window_hours = 72;
card.hass = { states };
assert.match(card.shadowRoot.innerHTML, /Värmeläge senaste 72 h: 50,0 %/);
assert.match(card.shadowRoot.innerHTML, /termostat \(senaste 72 h\)/);
states["sensor.status"].attributes.priority_room = "climate.missing";
card.hass = { states };
assert.match(card.shadowRoot.innerHTML, /Värmeläge senaste 72 h: —/);
delete states["sensor.status"].attributes.heating_history_window_hours;
card.hass = { states };
assert.match(card.shadowRoot.innerHTML, /Värmeläge period saknas/);
assert.doesNotMatch(card.shadowRoot.innerHTML, /Manuella kurvinställningar/);

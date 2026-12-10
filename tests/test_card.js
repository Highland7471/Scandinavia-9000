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

(async () => {
  const calls = [];
  states["number.vp_vs1_kurva_lutning"] = {
    state: "42",
    attributes: { min: 30, max: 50, step: 1 },
  };
  states["number.vp_vs1_kurva_rum_niva"] = {
    state: "20.0",
    attributes: { min: 15, max: 25, step: 0.1 },
  };
  card.hass = {
    states,
    callService: async (...args) => { calls.push(args); },
  };
  assert.match(card.shadowRoot.innerHTML, /Justera kurvan manuellt/);
  assert.match(card.shadowRoot.innerHTML, /min="30" max="50"\s+step="1"/);
  assert.match(card.shadowRoot.innerHTML, /min="15" max="25"\s+step="0.1"/);
  await card.writeCurveControl("number.vp_vs1_kurva_lutning", 43);
  assert.deepEqual(calls, [[
    "number", "set_value",
    { entity_id: "number.vp_vs1_kurva_lutning", value: 43 },
  ]]);
  await assert.rejects(
    card.writeCurveControl("number.vp_vs1_kurva_lutning", 50.5),
    /mellan 30 och 50/,
  );
  await assert.rejects(
    card.writeCurveControl("number.vp_vs1_kurva_rum_niva", 20.05),
    /steg om 0.1/,
  );
  await assert.rejects(
    card.writeCurveControl("number.other", 20),
    /Okänt kurvreglage/,
  );
  states["number.vp_vs1_kurva_rum_niva"].state = "unavailable";
  card.hass = {
    states,
    callService: async (...args) => { calls.push(args); },
  };
  await assert.rejects(
    card.writeCurveControl("number.vp_vs1_kurva_rum_niva", 20),
    /inte tillgängligt/,
  );
  assert.equal(calls.length, 1);
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

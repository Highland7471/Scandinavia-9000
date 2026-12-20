const assert = require("node:assert/strict");

global.HTMLElement = class {
  attachShadow() {
    let html = "";
    this.shadowRoot = {
      get innerHTML() { return html; },
      set innerHTML(value) { html = value; },
      querySelectorAll: () => [],
    };
  }
};
let Card;
global.customElements = { define: (_name, card) => { Card = card; } };
global.window = { customCards: [] };
require("../custom_components/heat_pump_curve_optimizer/varmekurva-controls-card.js");
assert.equal(global.window.customCards[0].type, "varmekurva-controls-card");

const card = new Card();
card.setConfig({});
const calls = [];
const states = {
  "number.vp_vs1_kurva_lutning": {
    state: "42",
    attributes: { min: 30, max: 50, step: 1 },
  },
  "number.vp_vs1_kurva_rum_niva": {
    state: "20.0",
    attributes: { min: 15, max: 25, step: 0.1 },
  },
};
card.hass = {
  states,
  callService: async (...args) => { calls.push(args); },
};

assert.match(card.shadowRoot.innerHTML, /Manuella kurvinställningar/);
assert.match(card.shadowRoot.innerHTML, /min="30" max="50"/);
assert.match(card.shadowRoot.innerHTML, /min="15" max="25"/);
assert.match(card.shadowRoot.innerHTML, /step="0.1"/);

(async () => {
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
  assert.match(card.shadowRoot.innerHTML, /value="unavailable"\s+disabled/);
  await assert.rejects(
    card.writeCurveControl("number.vp_vs1_kurva_rum_niva", 20),
    /inte tillgängligt/,
  );
  assert.equal(calls.length, 1);

  const slopeInput = { value: "43", min: "30", max: "50", step: "1", disabled: false };
  const levelInput = { value: "20", min: "15", max: "25", step: "0.1", disabled: false };
  const controls = [
    ["number.vp_vs1_kurva_lutning", slopeInput],
    ["number.vp_vs1_kurva_rum_niva", levelInput],
  ].map(([entityId, input]) => {
    const button = { disabled: false };
    const output = { textContent: "" };
    return {
      dataset: { entityId },
      querySelector: (selector) => ({
        input, button, output,
      }[selector === "input" ? "input" : selector === "button" ? "button" : "output"]),
    };
  });
  const cardHtml = card.shadowRoot.innerHTML;
  card.shadowRoot.querySelectorAll = () => controls;
  card._pendingControlValues["number.vp_vs1_kurva_lutning"] = "43";
  states["number.vp_vs1_kurva_lutning"].state = "44";
  card.hass = {
    states,
    callService: async (...args) => { calls.push(args); },
  };
  assert.equal(card.shadowRoot.innerHTML, cardHtml);
  assert.equal(slopeInput.value, "43");
  assert.equal(slopeInput.max, 50);
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

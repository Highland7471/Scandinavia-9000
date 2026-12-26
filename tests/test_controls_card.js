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
const cards = {};
global.customElements = { define: (name, card) => { cards[name] = card; } };
global.window = { customCards: [] };
require("../custom_components/heat_pump_curve_optimizer/varmekurva-controls-card.js");
assert.equal(global.window.customCards[0].type, "varmekurva-controls-card");
assert.equal(global.window.customCards[1].type, "varmekurva-breakpoints-card");

const card = new cards["varmekurva-controls-card"]();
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

  const breakpointCard = new cards["varmekurva-breakpoints-card"]();
  breakpointCard.setConfig({});
  const breakpointStates = {};
  for (const id of Object.values(breakpointCard._controlIds)) {
    breakpointStates[id] = { state: "0.0", attributes: { min: -5, max: 5, step: 0.1 } };
  }
  delete breakpointStates["number.vp_vs1_kurva_m30"];
  breakpointCard.hass = {
    states: breakpointStates,
    callService: async (...args) => { calls.push(args); },
  };
  assert.match(breakpointCard.shadowRoot.innerHTML, /Manuella knäckpunkter/);
  assert.match(breakpointCard.shadowRoot.innerHTML, /reglage saknas/);
  assert.equal((breakpointCard.shadowRoot.innerHTML.match(/class="curve-control"/g) || []).length, 6);
  await breakpointCard.writeCurveControl("number.vp_vs1_kurva_pm0", -1.5);
  assert.deepEqual(calls.at(-1), [
    "number", "set_value", { entity_id: "number.vp_vs1_kurva_pm0", value: -1.5 },
  ]);
  await assert.rejects(breakpointCard.writeCurveControl("number.vp_vs1_kurva_pm0", -5.1), /mellan -5 och 5/);
  await assert.rejects(breakpointCard.writeCurveControl("number.vp_vs1_kurva_m30", 1), /inte tillgängligt/);
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});

const assert = require("node:assert/strict");
const test = require("node:test");

const content = { replaceChildren(card) { this.card = card; }, textContent: "" };
let Card;
const customElementsRegistry = {};
let createdConfig;
const pictureCard = {};
global.HTMLElement = class {
  constructor() {
    this.style = {
      setProperty: (name, value) => { this.style[name] = value; },
    };
  }
  attachShadow() {
    this.shadowRoot = {
      innerHTML: "",
      querySelector: () => content,
    };
  }
  setAttribute(name, value) {
    this[name] = value;
  }
  click() {
    if (this.onclick) this.onclick();
  }
  dispatchEvent(event) {
    this.dispatchedEvent = event;
  }
};
global.window = {
  customCards: [],
  loadCardHelpers: async () => ({
    createCardElement: (config) => {
      createdConfig = config;
      return pictureCard;
    },
  }),
};
global.customElements = {
  define: (name, element) => {
    customElementsRegistry[name] = element;
    if (name === "scandinavia-heat-pump-card") Card = element;
  },
};
require("../custom_components/heat_pump_curve_optimizer/heat-pump-card.js");

test("registers a card using the bundled diagram and live heat-pump entities", async () => {
  assert.equal(window.customCards[0].type, "scandinavia-heat-pump-card");
  const card = new Card();
  card.setConfig({});
  assert.match(card.shadowRoot.innerHTML, /#card\s*\{\s*container-type:\s*inline-size/);
  const hass = { states: {} };
  card.hass = hass;
  await new Promise(setImmediate);
  assert.equal(createdConfig.type, "picture-elements");
  assert.equal(
    createdConfig.image,
    "/heat_pump_curve_optimizer/heat-pump-diagram.jpg",
  );
  assert.deepEqual(
    createdConfig.elements.map((element) => element.entity),
    [
      "sensor.vp_vvb_tank_tmp", "sensor.vp_rad_tank_tmp",
      "sensor.vp_framledning_tmp", "binary_sensor.vp_drift_kp1",
      "sensor.vp_ut_tmp", "sensor.vp_in_tmp", "sensor.vp_brine_in_tmp",
      "sensor.vp_brine_ut_tmp", "sensor.vp_vvb_hetgas_tmp",
      "sensor.vp_suggas_tmp", "sensor.vp_utetemperatur",
      "binary_sensor.vp_ts1_elpatron1", "binary_sensor.vp_vxv_vvb",
      "binary_sensor.vp_rad_shunt1_cp", "binary_sensor.vp_cp_kbp1_on",
      "binary_sensor.vp_cp", "sensor.vp_varme_sekundar_fl_bor",
    ],
  );
  const labels = createdConfig.elements.filter((element) => element.type === "state-label");
  assert.ok(labels.length > 0);
  for (const label of labels) {
    assert.equal(label.style.color, "#111111");
  }
  const compressorArrow = createdConfig.elements.find((element) =>
    element.entity === "binary_sensor.vp_drift_kp1"
  );
  assert.equal(compressorArrow.type, "custom:scandinavia-flow-arrow");
  assert.deepEqual(
    [compressorArrow.style.left, compressorArrow.style.top],
    ["36.59%", "35.82%"],
  );
  const heaterIndicator = createdConfig.elements.find((element) =>
    element.entity === "binary_sensor.vp_ts1_elpatron1"
  );
  assert.equal(heaterIndicator.type, "custom:scandinavia-heater-indicator");
  assert.deepEqual(
    [heaterIndicator.style.left, heaterIndicator.style.top],
    ["48.80%", "35.76%"],
  );
  const valveIndicator = createdConfig.elements.find((element) =>
    element.entity === "binary_sensor.vp_vxv_vvb"
  );
  assert.equal(valveIndicator.type, "custom:scandinavia-valve-indicator");
  assert.deepEqual(
    [valveIndicator.style.left, valveIndicator.style.top],
    ["60.03%", "35.76%"],
  );
  const pumpIndicators = createdConfig.elements.filter((element) =>
    [
      "binary_sensor.vp_rad_shunt1_cp",
      "binary_sensor.vp_cp_kbp1_on",
      "binary_sensor.vp_cp",
    ].includes(element.entity)
  );
  assert.equal(pumpIndicators.length, 3);
  const expectedRotations = {
    "binary_sensor.vp_rad_shunt1_cp": "90deg",
    "binary_sensor.vp_cp_kbp1_on": "270deg",
    "binary_sensor.vp_cp": "90deg",
  };
  const expectedPositions = {
    "binary_sensor.vp_rad_shunt1_cp": ["85.68%", "17.01%"],
    "binary_sensor.vp_cp_kbp1_on": ["20.96%", "52.96%"],
    "binary_sensor.vp_cp": ["54.95%", "35.82%"],
  };
  for (const indicator of pumpIndicators) {
    assert.equal(
      indicator.style.transform,
      `translate(-50%, -50%) rotate(${expectedRotations[indicator.entity]})`,
    );
    assert.deepEqual(
      [indicator.style.left, indicator.style.top],
      expectedPositions[indicator.entity],
    );
    assert.equal(indicator.type, "state-icon");
    assert.equal(indicator.icon, "mdi:triangle");
    assert.equal(indicator.state_color, true);
    assert.equal(indicator.style["--mdc-icon-size"], "min(12px, 2.4cqw)");
    assert.equal(indicator.style["--state-binary_sensor-on-color"], "#4caf50");
    assert.equal(indicator.style["--state-binary_sensor-off-color"], "#808080");
  }
  assert.equal(content.card, pictureCard);
  assert.equal(pictureCard.hass, hass);
});

test("draws the compressor arrow with a curved rear and follows its state", () => {
  const FlowArrow = customElementsRegistry["scandinavia-flow-arrow"];
  const arrow = new FlowArrow();
  arrow.setConfig({
    entity: "binary_sensor.vp_drift_kp1",
    title: "Kompressor 1",
  });
  assert.match(arrow.innerHTML, /Q-2 12 3 20 L23 14 L23 10 Z/);
  assert.equal(arrow["aria-label"], "Kompressor 1");
  assert.equal(arrow.style.width, "2.6%");
  assert.equal(arrow.style.aspectRatio, "1");

  arrow.hass = {
    states: { "binary_sensor.vp_drift_kp1": { state: "on" } },
  };
  assert.equal(arrow.style.color, "#4caf50");
  arrow.hass = {
    states: { "binary_sensor.vp_drift_kp1": { state: "off" } },
  };
  assert.equal(arrow.style.color, "#808080");
});

test("opens compressor more-info by click and keyboard", () => {
  const FlowArrow = customElementsRegistry["scandinavia-flow-arrow"];
  const arrow = new FlowArrow();
  arrow.setConfig({
    entity: "binary_sensor.vp_drift_kp1",
    title: "Kompressor 1",
  });
  assert.equal(arrow.role, "button");
  assert.equal(arrow.tabIndex, 0);

  arrow.click();
  assert.equal(arrow.dispatchedEvent.type, "hass-more-info");
  assert.equal(arrow.dispatchedEvent.detail.entityId, "binary_sensor.vp_drift_kp1");
  assert.equal(arrow.dispatchedEvent.bubbles, true);
  assert.equal(arrow.dispatchedEvent.composed, true);
  for (const key of ["Enter", " "]) {
    arrow.dispatchedEvent = undefined;
    let prevented = false;
    arrow.onkeydown({ key, preventDefault: () => { prevented = true; } });
    assert.equal(prevented, true);
    assert.equal(arrow.dispatchedEvent.detail.entityId, "binary_sensor.vp_drift_kp1");
  }
});

test("colors the heater background green on, transparent off, and amber when unknown", () => {
  const HeaterIndicator = customElementsRegistry["scandinavia-heater-indicator"];
  const indicator = new HeaterIndicator();
  indicator.setConfig({
    entity: "binary_sensor.vp_ts1_elpatron1",
    title: "Elpatron 1",
  });
  indicator.hass = {
    states: { "binary_sensor.vp_ts1_elpatron1": { state: "on" } },
  };
  assert.equal(indicator.style.backgroundColor, "#4caf50");
  assert.equal(indicator["aria-label"], "Elpatron 1: i drift");
  indicator.hass = {
    states: { "binary_sensor.vp_ts1_elpatron1": { state: "off" } },
  };
  assert.equal(indicator.style.backgroundColor, "transparent");
  assert.equal(indicator["aria-label"], "Elpatron 1: av");
  indicator.hass = {
    states: { "binary_sensor.vp_ts1_elpatron1": { state: "unavailable" } },
  };
  assert.equal(indicator.style.backgroundColor, "#ffb74d");
  assert.equal(indicator["aria-label"], "Elpatron 1: okänd");
  indicator.hass = { states: {} };
  assert.equal(indicator.style.backgroundColor, "#ffb74d");
  let prevented = false;
  indicator.onkeydown({ key: "Enter", preventDefault: () => { prevented = true; } });
  assert.equal(prevented, true);
  assert.equal(indicator.dispatchedEvent.type, "hass-more-info");
  assert.equal(indicator.dispatchedEvent.detail.entityId, "binary_sensor.vp_ts1_elpatron1");
});

test("colors the lower valve triangle when on and the upper one when off", () => {
  const ValveIndicator = customElementsRegistry["scandinavia-valve-indicator"];
  const indicator = new ValveIndicator();
  indicator.setConfig({
    entity: "binary_sensor.vp_vxv_vvb",
    title: "Växelventil varmvatten",
  });
  indicator.hass = { states: { "binary_sensor.vp_vxv_vvb": { state: "on" } } };
  assert.equal(indicator.style["--valve-lower-color"], "#4caf50");
  assert.equal(indicator.style["--valve-upper-color"], "transparent");
  indicator.hass = { states: { "binary_sensor.vp_vxv_vvb": { state: "off" } } };
  assert.equal(indicator.style["--valve-upper-color"], "#4caf50");
  assert.equal(indicator.style["--valve-lower-color"], "transparent");
  indicator.hass = { states: { "binary_sensor.vp_vxv_vvb": { state: "unavailable" } } };
  assert.equal(indicator.style["--valve-upper-color"], "transparent");
  assert.equal(indicator.style["--valve-lower-color"], "transparent");
  assert.equal(indicator["aria-label"], "Växelventil varmvatten: okänd");
  indicator.hass = { states: {} };
  assert.equal(indicator.style["--valve-upper-color"], "transparent");
  assert.equal(indicator.style["--valve-lower-color"], "transparent");
  indicator.click();
  assert.equal(indicator.dispatchedEvent.detail.entityId, "binary_sensor.vp_vxv_vvb");
});

test("allows a custom image path and rejects invalid card configuration", async () => {
  const card = new Card();
  card.setConfig({ image: "/local/custom-diagram.jpg" });
  await new Promise(setImmediate);
  assert.equal(createdConfig.image, "/local/custom-diagram.jpg");
  assert.throws(() => card.setConfig({ image: "" }), /icke-tom sträng/);
});

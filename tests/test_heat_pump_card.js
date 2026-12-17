const assert = require("node:assert/strict");
const test = require("node:test");

const content = { replaceChildren(card) { this.card = card; }, textContent: "" };
let Card;
let createdConfig;
const pictureCard = {};
global.HTMLElement = class {
  attachShadow() {
    this.shadowRoot = {
      innerHTML: "",
      querySelector: () => content,
    };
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
global.customElements = { define: (_name, card) => { Card = card; } };
require("../custom_components/heat_pump_curve_optimizer/heat-pump-card.js");

test("registers a card using the bundled diagram and live heat-pump entities", async () => {
  assert.equal(window.customCards[0].type, "scandinavia-heat-pump-card");
  const card = new Card();
  card.setConfig({});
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
  for (const indicator of pumpIndicators) {
    assert.equal(indicator.style.rotate, expectedRotations[indicator.entity]);
    assert.equal(indicator.type, "state-icon");
    assert.equal(indicator.icon, "mdi:triangle");
    assert.equal(indicator.state_color, true);
    assert.equal(indicator.style["--mdc-icon-size"], "10px");
    assert.equal(indicator.style["--state-binary_sensor-on-color"], "#4caf50");
    assert.equal(indicator.style["--state-binary_sensor-off-color"], "#808080");
  }
  assert.equal(content.card, pictureCard);
  assert.equal(pictureCard.hass, hass);
});

test("allows a custom image path and rejects invalid card configuration", async () => {
  const card = new Card();
  card.setConfig({ image: "/local/custom-diagram.jpg" });
  await new Promise(setImmediate);
  assert.equal(createdConfig.image, "/local/custom-diagram.jpg");
  assert.throws(() => card.setConfig({ image: "" }), /icke-tom sträng/);
});

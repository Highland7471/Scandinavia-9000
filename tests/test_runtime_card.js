const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

global.HTMLElement = class {
  attachShadow() {
    const nodes = {};
    this.shadowRoot = {
      querySelector: (selector) => nodes[selector] ||= { textContent: "" },
    };
  }
};
global.window = { customCards: [] };
let Card;
global.customElements = { define: (_name, card) => { Card = card; } };
const source = fs.readFileSync(path.join(__dirname, "../custom_components/heat_pump_curve_optimizer/runtime-card.js"), "utf8");
vm.runInThisContext(`${source}\nglobalThis.runtimeTest = { runtimeDayStart, runtimeDailyChange };`);

const ids = {
  compressor: "sensor.vp_drifttid_kompressor1",
  starts: "sensor.vp_antal_starter_kompressor1",
};
const state = (value) => ({ state: String(value) });
const getText = (card, id) => card.shadowRoot.querySelector(`#${id}`).textContent;
const wait = () => new Promise(setImmediate);

test("calendar day follows Home Assistant time zone and daylight saving", () => {
  const start = runtimeTest.runtimeDayStart;
  assert.equal(new Date(start(new Date("2026-03-29T15:00:00Z"), "Europe/Stockholm")).toISOString(),
    "2026-03-28T23:00:00.000Z");
  assert.equal(new Date(start(new Date("2026-10-25T15:00:00Z"), "Europe/Stockholm")).toISOString(),
    "2026-10-24T22:00:00.000Z");
  assert.equal(new Date(start(new Date("2026-12-13T00:00:00Z"), "Asia/Kathmandu")).toISOString(),
    "2026-12-12T18:15:00.000Z");
  assert.throws(() => start(new Date(), null));
});

test("daily counter requires a midnight baseline and rejects resets", () => {
  const start = Date.parse("2026-12-12T23:00:00Z");
  const row = (value, time) => ({ state: String(value), last_changed: time });
  const midnight = new Date(start).toISOString();
  assert.equal(runtimeTest.runtimeDailyChange([row(100, midnight), row("unavailable", midnight), row(103, midnight)], 105, start), 5);
  assert.equal(runtimeTest.runtimeDailyChange([row(100, new Date(start + 1000).toISOString())], 105, start), null);
  assert.equal(runtimeTest.runtimeDailyChange([row(100, midnight), row(2, midnight)], 105, start), null);
  assert.equal(runtimeTest.runtimeDailyChange([row("unavailable", midnight)], 105, start), null);
  assert.equal(runtimeTest.runtimeDailyChange([row(100, midnight)], null, start), null);
});

test("renders lifetime values and today's counters from recorded history", async () => {
  const card = new Card();
  card.setConfig({});
  const start = runtimeTest.runtimeDayStart(new Date(), "Europe/Stockholm");
  const midnight = new Date(start).toISOString();
  const history = (id, value) => [{ entity_id: id, state: String(value), last_changed: midnight }];
  const states = {
    "sensor.vp_drifttid_ccv": state(26606),
    [ids.compressor]: state(8890),
    "sensor.vp_drifttid_tillsats1": state(114),
    [ids.starts]: state(11398),
  };
  let url;
  card.hass = {
    config: { time_zone: "Europe/Stockholm" }, states,
    callApi: async (method, path) => {
      assert.equal(method, "GET");
      url = path;
      return [history(ids.compressor, 8879), history(ids.starts, 11388)];
    },
  };
  await wait();
  assert.match(url, /history\/period\//);
  assert.equal(getText(card, "controller"), "26606 h");
  assert.equal(getText(card, "starts-today"), "10");
  assert.equal(getText(card, "hours-today"), "11 h");
  assert.equal(getText(card, "average"), "66 min/start");
  assert.equal(getText(card, "status"), "");
  states[ids.starts] = state(11388);
  card.hass = card._hass;
  assert.equal(getText(card, "starts-today"), "0");
  assert.equal(getText(card, "average"), "–");
  states[ids.compressor] = state("unavailable");
  card.hass = card._hass;
  assert.equal(getText(card, "hours-today"), "–");
  assert.match(getText(card, "status"), /Dygnsvärden saknas/);
});

test("history errors are logged and surfaced without stale values", async () => {
  const card = new Card();
  card.setConfig({});
  const original = console.error;
  let logged = false;
  console.error = () => { logged = true; };
  try {
    card.hass = {
      config: { time_zone: "Europe/Stockholm" }, states: {},
      callApi: async () => { throw new Error("offline"); },
    };
    await wait();
    assert.equal(getText(card, "hours-today"), "–");
    assert.equal(getText(card, "status"), "Kunde inte läsa historiken från Home Assistant.");
    assert.equal(logged, true);
  } finally {
    console.error = original;
  }
});

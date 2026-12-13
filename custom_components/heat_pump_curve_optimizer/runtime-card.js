const RUNTIME_ENTITIES = {
  controller: "sensor.vp_drifttid_ccv",
  compressor: "sensor.vp_drifttid_kompressor1",
  auxiliary: "sensor.vp_drifttid_tillsats1",
  starts: "sensor.vp_antal_starter_kompressor1",
};

function runtimeDayStart(now, timeZone) {
  if (!timeZone) throw new Error("Home Assistants tidszon saknas");
  const formatter = new Intl.DateTimeFormat("en-US", {
    timeZone, year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit", hourCycle: "h23",
  });
  const parts = (date) => Object.fromEntries(
    formatter.formatToParts(date).filter((part) => part.type !== "literal")
      .map((part) => [part.type, Number(part.value)])
  );
  const current = parts(now);
  const midnight = Date.UTC(current.year, current.month - 1, current.day);
  let timestamp = midnight;
  for (let i = 0; i < 4; i++) {
    const local = parts(new Date(timestamp));
    const localTime = Date.UTC(local.year, local.month - 1, local.day,
      local.hour, local.minute, local.second);
    const difference = midnight - localTime;
    if (difference === 0) return timestamp;
    timestamp += difference;
  }
  throw new Error("Kan inte fastställa midnatt i Home Assistants tidszon");
}

function runtimeCounterValue(state) {
  if (!state || typeof state.state !== "string" || state.state.trim() === "") return null;
  const value = Number(state.state);
  return Number.isFinite(value) && value >= 0 ? value : null;
}

function runtimeDailyChange(history, current, start) {
  if (!Array.isArray(history) || history.length === 0 || current === null) return null;
  const firstTime = Date.parse(history[0].last_changed || history[0].last_updated);
  const first = runtimeCounterValue(history[0]);
  if (!Number.isFinite(firstTime) || firstTime > start || first === null) return null;
  let previous = first;
  for (const state of history.slice(1)) {
    const value = runtimeCounterValue(state);
    if (value === null) continue;
    if (value < previous) return null;
    previous = value;
  }
  return current < previous ? null : current - first;
}

class ScandinaviaRuntimeCard extends HTMLElement {
  setConfig(config) {
    this.config = config;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `
        <style>
          ha-card { padding: 16px; }
          h2 { font-size: 20px; font-weight: 500; margin: 0 0 12px; }
          h3 { font-size: 16px; margin: 16px 0 8px; }
          .row { display: flex; justify-content: space-between; gap: 16px; padding: 8px 0; }
          p { color: var(--secondary-text-color); font-size: 13px; }
        </style>
        <ha-card>
          <h2>Värmepumpens drifttider</h2>
          <div class="row"><span>Drifttid styrsystem</span><span id="controller">–</span></div>
          <div class="row"><span>Drifttid kompressor</span><span id="compressor">–</span></div>
          <div class="row"><span>Drifttid tillsats</span><span id="auxiliary">–</span></div>
          <div class="row"><span>Kompressorstarter totalt</span><span id="starts-total">–</span></div>
          <h3>Kompressor idag</h3>
          <div class="row"><span>Starter</span><span id="starts-today">–</span></div>
          <div class="row"><span>Drifttid</span><span id="hours-today">–</span></div>
          <div class="row"><span>Genomsnitt per start</span><span id="average">–</span></div>
          <p id="status" role="status"></p>
          <p>Dygnets drifttid divideras med antalet starter. Timräknarens upplösning är 1 timme; pågående drift över midnatt kan påverka genomsnittet.</p>
        </ha-card>`;
    }
    if (this._hass) this.hass = this._hass;
  }

  connectedCallback() {
    if (!this._timer) this._timer = setInterval(() => this._refresh(), 60000);
    if (this._hass) this._refresh();
  }

  disconnectedCallback() {
    clearInterval(this._timer);
    this._timer = null;
    this._generation = (this._generation || 0) + 1;
    this._loading = false;
  }

  set hass(hass) {
    this._hass = hass;
    if (!this.config) return;
    try {
      const start = runtimeDayStart(new Date(), hass.config.time_zone);
      this._currentStart = start;
      if (this._start !== start && !this._loading) this._refresh();
    } catch (error) {
      this._currentStart = null;
      this._history = null;
      this._error = "Kunde inte fastställa dygnets början.";
      console.error("Scandinavia 9000: tidszonsfel", error);
    }
    this._render();
  }

  async _refresh() {
    if (!this._hass || !this.config || this._loading) return;
    let start;
    try {
      start = runtimeDayStart(new Date(), this._hass.config.time_zone);
    } catch (error) {
      this._currentStart = null;
      this._history = null;
      this._error = "Kunde inte fastställa dygnets början.";
      console.error("Scandinavia 9000: tidszonsfel", error);
      this._render();
      return;
    }
    this._currentStart = start;
    if (this._start !== start) this._history = null;
    this._start = start;
    this._loading = true;
    const generation = this._generation || 0;
    const ids = [RUNTIME_ENTITIES.compressor, RUNTIME_ENTITIES.starts];
    const path = `history/period/${encodeURIComponent(new Date(start).toISOString())}` +
      `?filter_entity_id=${encodeURIComponent(ids.join(","))}&end_time=${encodeURIComponent(new Date().toISOString())}&no_attributes&significant_changes_only=0`;
    try {
      const histories = await this._hass.callApi("GET", path);
      if (generation !== (this._generation || 0)) return;
      if (!Array.isArray(histories)) throw new Error("Ogiltigt historiksvar");
      this._history = Object.fromEntries(histories.filter((items) =>
        Array.isArray(items) && items[0]?.entity_id).map((items) => [items[0].entity_id, items]));
      this._error = null;
    } catch (error) {
      if (generation !== (this._generation || 0)) return;
      this._history = null;
      this._error = "Kunde inte läsa historiken från Home Assistant.";
      console.error("Scandinavia 9000: historiken kunde inte läsas", error);
    } finally {
      if (generation === (this._generation || 0)) {
        this._loading = false;
        this._render();
      }
    }
  }

  _render() {
    const states = this._hass.states;
    const value = (key) => runtimeCounterValue(states[RUNTIME_ENTITIES[key]]);
    const set = (id, text) => { this.shadowRoot.querySelector(`#${id}`).textContent = text; };
    for (const key of ["controller", "compressor", "auxiliary"]) {
      const number = value(key);
      set(key, number === null ? "–" : `${number} h`);
    }
    const starts = value("starts");
    set("starts-total", starts === null ? "–" : String(starts));
    let hoursToday = null;
    let startsToday = null;
    if (this._history && this._start === this._currentStart) {
      hoursToday = runtimeDailyChange(this._history[RUNTIME_ENTITIES.compressor], value("compressor"), this._start);
      startsToday = runtimeDailyChange(this._history[RUNTIME_ENTITIES.starts], starts, this._start);
    }
    set("hours-today", hoursToday === null ? "–" : `${hoursToday} h`);
    set("starts-today", startsToday === null ? "–" : String(startsToday));
    set("average", hoursToday === null || startsToday === null || startsToday === 0
      ? "–" : `${Math.round(hoursToday * 60 / startsToday)} min/start`);
    set("status", this._error || (this._loading && !this._history
      ? "Läser historik..." : hoursToday === null || startsToday === null
        ? "Dygnsvärden saknas: kontrollera entiteterna och historiken sedan midnatt." : ""));
  }

  getCardSize() { return 5; }
}

customElements.define("scandinavia-runtime-card", ScandinaviaRuntimeCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "scandinavia-runtime-card",
  name: "Scandinavia 9000 drifttider",
  description: "Drifttider och kompressorstarter idag.",
});

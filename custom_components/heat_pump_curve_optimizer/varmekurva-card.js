class VarmekurvaCard extends HTMLElement {
  setConfig(config) {
    const required = ["lutning", "niva", "ute", "tank", "borvarde", "radiatorstopp"];
    const missing = required.filter((key) => !config[key]);
    if (missing.length) {
      throw new Error(`Värmekurva: saknar inställningar: ${missing.join(", ")}`);
    }
    this.config = config;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    if (!this.config) return;
    const read = (key, attribute) => {
      const entity = hass.states[this.config[key]];
      const state = attribute ? entity?.attributes?.[attribute] : entity?.state;
      if (state === undefined || state === null || state === "" ||
          state === "unknown" || state === "unavailable") return null;
      const value = Number(state);
      return Number.isFinite(value) ? value : null;
    };
    const slope = read("lutning");
    let level = read("niva");
    if (level === null && this.config.status) {
      const status = hass.states[this.config.status];
      level = Number(status?.attributes?.room_level_at_zero_outdoor);
      if (!Number.isFinite(level)) level = null;
    }
    const outdoor = read("ute");
    const tank = read("tank");
    const target = read("borvarde");
    const stop = read("radiatorstopp", "temperature");
    const recommended = read("rekommenderad");
    const status = this.config.status ? hass.states[this.config.status] : null;
    const historyWindow = status?.attributes?.heating_history_window_hours;
    const priorityRoom = status?.attributes?.priority_room;
    const priorityThermostat = typeof priorityRoom === "string" && priorityRoom.trim()
      ? hass.states[priorityRoom]?.attributes?.friendly_name || priorityRoom
      : null;
    const rooms = status?.attributes?.rooms || {};
    const roomCount = Object.keys(rooms).length;
    const values = [slope, level, outdoor, tank, target, stop, recommended, priorityThermostat, roomCount, historyWindow, JSON.stringify(rooms)];
    if (this.lastValues && values.every((value, i) => value === this.lastValues[i])) return;
    this.lastValues = values;
    this.render({ slope, level, outdoor, tank, target, stop, recommended, priorityThermostat, rooms, hass, priorityRoom, historyWindow });
  }

  render({ slope, level, outdoor, tank, target, stop, recommended, priorityThermostat, rooms, hass, priorityRoom, historyWindow }) {
    const format = (value) => value === null ? "saknas" : `${value.toFixed(1).replace(".", ",")} °C`;
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
    const formatPercent = (value) => {
      if (typeof value !== "number" || !isFinite(value)) return "—";
      return `${(value * 100).toFixed(1).replace(".", ",")} %`;
    };
    const card = (content) => {
      this.shadowRoot.innerHTML = `
        <style>
          ha-card { padding: 16px; }
          h2 { font-size: 20px; font-weight: 500; margin: 0 0 6px; }
          p { color: var(--secondary-text-color); font-size: 13px; margin: 5px 0 10px; }
          svg { display: block; width: 100%; height: auto; overflow: visible; }
          svg text { fill: var(--secondary-text-color); font-size: 11px; }
          .grid { stroke: var(--divider-color, #ccc); stroke-width: 1; }
          .current-curve { fill: none; stroke: #e67e22; stroke-width: 3; }
          .recommended-curve { fill: none; stroke: #16a085; stroke-width: 3; stroke-dasharray: 7 5; }
          .tank { fill: #2980b9; }
          .target { fill: #8e44ad; }
          .swatch.current-curve { background: #e67e22; }
          .swatch.recommended-curve { background: #16a085; }
          .swatch.tank { background: #2980b9; }
          .swatch.target { background: #8e44ad; }
          .legend { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; margin-top: 8px; }
          .swatch { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px; }
          .values { display: flex; flex-wrap: wrap; gap: 6px 16px; font-size: 13px; margin-top: 10px; }
          .thermostat-list { font-size: 12px; margin-top: 8px; color: var(--secondary-text-color); }
          .thermostat-row { display: flex; align-items: center; padding: 4px 0; }
          .thermostat-name { flex: 1; }
          .thermostat-percent { margin-left: 0.5em; white-space: nowrap; }
        </style>
        <ha-card><h2>Värmekurva</h2>${content}</ha-card>`;
    };
    if (slope === null || level === null) {
      card("<p>Kurvan kan inte visas: lutning eller rumsnivå saknas.</p>");
      return;
    }
    if (stop === null || stop <= 0) {
      card("<p>Kurvan kan inte visas: radiatorstoppets inställda temperatur saknas eller är inte positiv.</p>");
      return;
    }

    const curve = (temperature, curveSlope) =>
      20 + (curveSlope - 20) * ((stop - temperature) / stop) ** 0.77 + level - 20;
    const minX = -30, maxX = stop;
    const count = Math.ceil((maxX - minX) / 0.5);
    const temperatures = Array.from({ length: count + 1 }, (_, i) =>
      maxX - (maxX - minX) * i / count
    );
    const samples = [
      0,
      ...temperatures.map((temperature) => curve(temperature, slope)),
      ...(recommended === null
        ? []
        : temperatures.map((temperature) => curve(temperature, recommended))),
    ];
    if (outdoor !== null && outdoor >= minX && outdoor <= maxX) {
      if (tank !== null) samples.push(tank);
      if (target !== null) samples.push(target);
    }
    const minY = Math.min(0, Math.floor(Math.min(...samples) / 10) * 10);
    const maxY = Math.max(70, Math.ceil(Math.max(...samples) / 10) * 10);
    const x = (v) => 54 + (maxX - v) / (maxX - minX) * 416;
    const y = (v) => 20 + (maxY - v) / (maxY - minY) * 220;
    const gridY = Array.from({ length: 6 }, (_, i) => {
      const value = minY + (maxY - minY) * i / 5;
      return `<line class="grid" x1="54" y1="${y(value)}" x2="470" y2="${y(value)}"/>
        <text x="46" y="${y(value) + 4}" text-anchor="end">${value.toFixed(0)}</text>`;
    }).join("");
    const ticks = [maxX, ...[20, 10, 0, -10, -20].filter((value) => maxX - value >= 3), minX];
    const gridX = ticks.map((value) =>
      `<line class="grid" x1="${x(value)}" y1="20" x2="${x(value)}" y2="240"/>
       <text x="${x(value)}" y="257" text-anchor="middle">${value.toString().replace(".", ",")}</text>`
    ).join("");
    const marker = (value, css) => outdoor !== null && value !== null &&
      outdoor >= minX && outdoor <= maxX
      ? `<circle class="${css}" cx="${x(outdoor)}" cy="${y(value)}" r="5"/>` : "";
    const makeCurvePath = (curveSlope) => temperatures.map((temperature, i) =>
      `${i === 0 ? "M" : "L"} ${x(temperature)} ${y(curve(temperature, curveSlope))}`
    ).join(" ");
    const currentCurvePath = makeCurvePath(slope);
    const recommendedCurvePath = recommended === null ? "" : makeCurvePath(recommended);
    
    let thermostatListHtml = "";
    if (this.config.status && Object.keys(rooms).length > 0) {
      const priorityHeatingFraction = rooms[priorityRoom]?.heating_fraction ?? 0;
      const period = typeof historyWindow === "number" && Number.isFinite(historyWindow) && historyWindow > 0
        ? `senaste ${historyWindow} h` : "period saknas";
      thermostatListHtml = `
        <p>Värmeläge ${period}: ${formatPercent(priorityHeatingFraction)}</p>
        <p>Värmeläge per övervakad termostat (${period}):</p>
        <div class="thermostat-list">
          ${Object.entries(rooms).map(([entityId, data]) => {
            const entity = hass?.states[entityId];
            const name = entity?.attributes?.friendly_name || entityId;
            return `<div class="thermostat-row"><span class="thermostat-name">${escapeHtml(name)}</span><span class="thermostat-percent">${formatPercent(data.heating_fraction)}</span></div>`;
          }).join("")}
        </div>`;
    }
    
    card(`
      <p>Aktuell och rekommenderad kurva enligt angiven formel fram till radiatorstoppet. Knäckpunkter och begränsningar ingår inte.</p>
      <svg viewBox="0 0 490 285" role="img" aria-label="Aktuell och rekommenderad värmekurva med aktuell tanktemperatur och framledningens börvärde">
        ${gridY}${gridX}
        <text x="54" y="12">Framledning / tank (°C)</text>
        <text x="262" y="279" text-anchor="middle">Utetemperatur (°C)</text>
        <path class="current-curve" d="${currentCurvePath}"/>
        ${recommended === null ? "" : `<path class="recommended-curve" d="${recommendedCurvePath}"/>`}
        ${marker(tank, "tank")}${marker(target, "target")}
      </svg>
      <div class="legend">
        <span><i class="swatch current-curve"></i>Aktuell kurva</span>
        <span><i class="swatch recommended-curve"></i>Beräknad kurva</span>
        <span><i class="swatch tank"></i>Tanktemperatur</span>
        <span><i class="swatch target"></i>Uppmätt börvärde</span>
      </div>
      <div class="values">
        <span>Ute: ${format(outdoor)}</span><span>Tank: ${format(tank)}</span>
        <span>Börvärde: ${format(target)}</span><span>Kurvvärde vid 0 °C: ${format(slope)}</span>
        <span>Rekommenderat värde vid 0 °C: ${format(recommended)}</span>
        <span>Parallellförskjutning: ${format(level)}</span><span>Radiatorstopp: ${format(stop)}</span>
      </div>
      ${this.config.status
        ? `<p>Styrande termostat: ${escapeHtml(priorityThermostat || "saknas")}</p>` : ""}
      ${outdoor !== null && (outdoor < minX || outdoor > maxX)
        ? "<p>Aktuell utetemperatur ligger utanför diagrammets område.</p>" : ""}
      ${thermostatListHtml}
    `);
  }

  getCardSize() { return 5; }
}

customElements.define("varmekurva-card", VarmekurvaCard);

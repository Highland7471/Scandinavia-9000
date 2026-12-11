class ScandinaviaAlarmCard extends HTMLElement {
  setConfig(config) {
    this.config = config;
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    if (!this.config) return;
    const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
    const status = (entity) => {
      if (entity?.state === "on") return "Aktivt";
      if (entity?.state === "off") return "Inaktivt";
      return "Okänt";
    };
    const summary = ["A", "B", "C", "D", "E"].map((category) => {
      const state = status(hass.states[`binary_sensor.vp_summa_${category.toLowerCase()}_larm`]);
      return `<li>Summalarm ${category}: <strong>${state}</strong></li>`;
    }).join("");
    const allAlarms = Object.entries(hass.states)
      .filter(([id, entity]) => id.startsWith("binary_sensor.") &&
        entity.attributes?.scandinavia_alarm === true);
    const alarms = allAlarms.filter(([, entity]) => entity.state !== "off")
      .sort(([, a], [, b]) => a.attributes.alarm_address - b.attributes.alarm_address);
    const rows = alarms.map(([id, entity]) => {
      const name = entity.attributes.friendly_name || id;
      return `<li>${escape(entity.attributes.alarm_category)}: ${escape(name)} — ${status(entity)}</li>`;
    }).join("");
    const missing = Math.max(0, 136 - new Set(
      allAlarms.map(([, entity]) => entity.attributes.alarm_address)
    ).size);
    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        h2 { font-size: 20px; font-weight: 500; margin: 0 0 10px; }
        h3 { font-size: 16px; margin: 16px 0 8px; }
        ul { margin: 0; padding-left: 20px; }
        p { color: var(--secondary-text-color); font-size: 13px; }
      </style>
      <ha-card>
        <h2>Värmepumpens larm</h2>
        <h3>Summalarm</h3><ul>${summary}</ul>
        <h3>Aktiva eller okända larm</h3>
        ${rows ? `<ul>${rows}</ul>` : !missing
          ? "<p>Inga aktiva eller okända enskilda larm.</p>"
          : ""}
        ${missing ? `<p>${missing} enskilda larm saknas och har okänd status.</p>` : ""}
        <p>Enskilda larm kan gälla utrustning som inte är installerad. Kortet är skrivskyddat.</p>
      </ha-card>`;
  }

  getCardSize() { return 4; }
}

customElements.define("scandinavia-alarm-card", ScandinaviaAlarmCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "scandinavia-alarm-card",
  name: "Scandinavia 9000 larm",
  description: "Summalarm och aktuella enskilda larm.",
});

class ScandinaviaAlarmCard extends HTMLElement {
  setConfig(config) {
    this.config = config;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `
        <style>
          ha-card { padding: 16px; }
          h2 { font-size: 20px; font-weight: 500; margin: 0 0 10px; }
          h3 { font-size: 16px; margin: 16px 0 8px; }
          ul { margin: 0; padding-left: 20px; }
          p { color: var(--secondary-text-color); font-size: 13px; }
          .active { color: var(--error-color, #b71c1c); }
          .cleared { color: var(--success-color, #176b2c); }
          #summary {
            --ha-card-background: transparent;
            --ha-card-box-shadow: none;
            --ha-card-border-width: 0px;
          }
        </style>
        <ha-card>
          <h2>Värmepumpens larm</h2>
          <h3>Summalarm</h3>
          <div id="summary"><p>Laddar summalarm...</p></div>
          <p id="summary-status" role="status"></p>
          <h3>Aktiva eller okända larm</h3>
          <div id="alarms"></div>
          <h3>Senast återgångna larm</h3>
          <div id="history"></div>
        </ha-card>`;
      this._initializeSummary();
    }
    if (this._hass) this.hass = this._hass;
  }

  async _initializeSummary() {
    try {
      const helpers = await window.loadCardHelpers();
      this._summaryCard = helpers.createCardElement({
        type: "glance",
        show_name: true,
        show_icon: true,
        show_state: false,
        state_color: true,
        entities: ["A", "B", "C", "D", "E"].map((category) => ({
          entity: `binary_sensor.vp_summa_${category.toLowerCase()}_larm`,
          name: `Summalarm ${category}`,
        })),
      });
      if (this._hass) this._summaryCard.hass = this._hass;
      this.shadowRoot.querySelector("#summary").replaceChildren(this._summaryCard);
    } catch (error) {
      console.error("Kunde inte ladda summalarmens indikeringar", error);
      this.shadowRoot.querySelector("#summary").textContent =
        "Kunde inte ladda summalarmens indikeringar.";
    }
  }

  set hass(hass) {
    if (!this.config) return;
    this._hass = hass;
    if (this._summaryCard) this._summaryCard.hass = hass;
    const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
    const status = (entity) => {
      if (entity?.state === "on") return "Aktivt";
      if (entity?.state === "off") return "Inaktivt";
      return "Okänt";
    };
    const formatTime = (value) => {
      if (!value) return "tidpunkt okänd";
      const date = new Date(value);
      if (!Number.isFinite(date.getTime())) return "tidpunkt okänd";
      return new Intl.DateTimeFormat("sv-SE", {
        timeZone: hass.config?.time_zone,
        year: "numeric", month: "2-digit", day: "2-digit",
        hour: "2-digit", minute: "2-digit",
      }).format(date);
    };
    const historyEntities = Object.values(hass.states).filter(
      (entity) => entity.attributes?.scandinavia_alarm_history === true
    );
    const history = historyEntities.length === 1 ? historyEntities[0].attributes : null;
    const unknownSummary = ["A", "B", "C", "D", "E"].filter((category) =>
      status(hass.states[`binary_sensor.vp_summa_${category.toLowerCase()}_larm`]) === "Okänt");
    this.shadowRoot.querySelector("#summary-status").textContent = unknownSummary.length
      ? `Okänd status för summalarm: ${unknownSummary.join(", ")}.` : "";
    const excluded = new Set([
      105, 106, 107, 118, 161, 167, 171, 172, 173, 201, 202, 203, 204,
      225, 226, 227, 228, 229, 230, 253, 254, 255, 256, 257, 258, 265, 266,
    ]);
    const address = ([id, entity]) => {
      let value = entity.attributes?.scandinavia_alarm === true
        ? entity.attributes.alarm_address : null;
      if (value === null && entity.state === "unavailable") {
        const match = /^binary_sensor\.vp_larm_(\d+)$/.exec(id);
        if (match) value = Number(match[1]);
      }
      if (excluded.has(value)) return null;
      return (value >= 101 && value <= 121) || (value >= 160 && value <= 178) ||
        (value >= 201 && value <= 296) ? value : null;
    };
    const allAlarms = Object.entries(hass.states)
      .filter((entry) => entry[0].startsWith("binary_sensor.") && address(entry) !== null);
    const alarms = allAlarms.filter(([, entity]) => entity.state !== "off")
      .sort((a, b) => address(a) - address(b));
    const rows = alarms.map(([id, entity]) => {
      const name = entity.attributes.friendly_name || id;
      const currentStatus = status(entity);
      const date = currentStatus === "Aktivt"
        ? ` — Registrerat: ${escape(formatTime(history?.active?.[address([id, entity])]))}` : "";
      const style = currentStatus === "Aktivt" ? ' class="active"' : "";
      return `<li${style}>${escape(entity.attributes.alarm_category || "Okänd kategori")}: ${escape(name)} — ${currentStatus}${date}</li>`;
    }).join("");
    const missing = Math.max(0, 136 - excluded.size - new Set(
      allAlarms.map(address)
    ).size);
    this.shadowRoot.querySelector("#alarms").innerHTML = `
      ${rows ? `<ul>${rows}</ul>` : !missing
        ? "<p>Inga aktiva eller okända enskilda larm.</p>"
        : ""}`;
    const recent = Array.isArray(history?.recent) ? history.recent.slice(0, 5) : null;
    this.shadowRoot.querySelector("#history").innerHTML = recent === null
      ? `<p>${historyEntities.length > 1
        ? "Flera larmhistoriker hittades; det går inte att avgöra vilken som ska visas."
        : "Larmhistorik är inte tillgänglig."}</p>`
      : recent.length
        ? `<ul>${recent.map((event) => `<li class="cleared">${escape(event.category || "Okänd kategori")}: ${escape(event.name || `Larm ${event.address}`)} — Återgått: ${escape(formatTime(event.cleared))}</li>`).join("")}</ul>`
        : "<p>Inga registrerade återgångar.</p>";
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

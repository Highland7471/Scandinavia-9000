const HEAT_PUMP_IMAGE = "/heat_pump_curve_optimizer/heat-pump-diagram.jpg";

const pumpStateIcon = (entity, title, left, top, rotate) => ({
  entity,
  title,
  icon: "mdi:triangle",
  state_color: true,
  style: {
    left,
    top,
    rotate,
    "--mdc-icon-size": "10px",
    "--state-binary_sensor-on-color": "#4caf50",
    "--state-binary_sensor-off-color": "#808080",
  },
  type: "state-icon",
});

const HEAT_PUMP_ELEMENTS = [
  {
    entity: "sensor.vp_vvb_tank_tmp",
    style: { left: "90%", top: "60%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_rad_tank_tmp",
    style: { left: "90%", top: "10%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_framledning_tmp",
    style: { left: "52%", top: "29%" },
    type: "state-label",
  },
  {
    entity: "binary_sensor.vp_drift_kp1",
    style: { left: "36%", top: "36%" },
    type: "state-icon",
  },
  {
    entity: "sensor.vp_ut_tmp",
    style: { left: "46%", top: "29%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_in_tmp",
    style: { left: "51%", top: "65%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_brine_in_tmp",
    style: { left: "25%", top: "29%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_brine_ut_tmp",
    style: { left: "25%", top: "45%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_vvb_hetgas_tmp",
    style: { left: "37%", top: "29%", "font-size": "80%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_suggas_tmp",
    style: { left: "37%", top: "56%", "font-size": "80%" },
    type: "state-label",
  },
  {
    entity: "sensor.vp_utetemperatur",
    style: { left: "10%", top: "18%" },
    type: "state-label",
  },
  {
    entity: "binary_sensor.vp_ts1_elpatron1",
    style: { left: "49%", top: "35%" },
    type: "state-icon",
  },
  {
    entity: "binary_sensor.vp_vxv_vvb",
    style: { left: "61%", top: "36%" },
    type: "state-icon",
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_rad_shunt1_cp",
      "Radiatorpump",
      "86%",
      "17%",
      "90deg",
    ),
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_cp_kbp1_on",
      "Köldbärarpump",
      "21%",
      "53%",
      "270deg",
    ),
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_cp",
      "Värmepumpens cirkulationspump",
      "55%",
      "36%",
      "90deg",
    ),
  },
  {
    entity: "sensor.vp_varme_sekundar_fl_bor",
    style: { left: "90%", top: "1%" },
    type: "state-label",
  },
];

class ScandinaviaHeatPumpCard extends HTMLElement {
  setConfig(config) {
    if (!config || typeof config !== "object" || Array.isArray(config)) {
      throw new Error("Värmepumpskortets konfiguration måste vara ett objekt.");
    }
    if (
      config.image !== undefined &&
      (typeof config.image !== "string" || !config.image.trim())
    ) {
      throw new Error("Bildens sökväg måste vara en icke-tom sträng.");
    }
    this.config = config;
    if (!this.shadowRoot) {
      this.attachShadow({ mode: "open" });
      this.shadowRoot.innerHTML = `
        <style>:host { display: block; }</style>
        <div id="card"></div>`;
    }
    this._renderCard();
  }

  set hass(hass) {
    this._hass = hass;
    if (this._card) this._card.hass = hass;
    else if (this.config) this._renderCard();
  }

  async _renderCard() {
    if (this._loading) return;
    this._loading = true;
    try {
      const helpers = await window.loadCardHelpers();
      const card = helpers.createCardElement({
        type: "picture-elements",
        image: this.config.image || HEAT_PUMP_IMAGE,
        elements: HEAT_PUMP_ELEMENTS,
      });
      if (this._hass) card.hass = this._hass;
      this.shadowRoot.querySelector("#card").replaceChildren(card);
      this._card = card;
    } catch (error) {
      console.error("Scandinavia 9000: kunde inte skapa värmepumpskortet", error);
      this.shadowRoot.querySelector("#card").textContent =
        "Kunde inte ladda värmepumpsschemat.";
    } finally {
      this._loading = false;
    }
  }

  getCardSize() {
    return this._card && typeof this._card.getCardSize === "function"
      ? this._card.getCardSize() : 6;
  }
}

customElements.define("scandinavia-heat-pump-card", ScandinaviaHeatPumpCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "scandinavia-heat-pump-card",
  name: "Scandinavia 9000 värmepumpsschema",
  description: "Värmepumpens schema med aktuella driftvärden.",
});

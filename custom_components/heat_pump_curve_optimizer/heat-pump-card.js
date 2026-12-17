const HEAT_PUMP_IMAGE = "/heat_pump_curve_optimizer/heat-pump-diagram.jpg";

const pumpStateIcon = (entity, title, left, top, rotate) => ({
  entity,
  title,
  icon: "mdi:triangle",
  state_color: true,
  style: {
    left,
    top,
    transform: `translate(-50%, -50%) rotate(${rotate})`,
    "--mdc-icon-size": "min(12px, 2.4cqw)",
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
    title: "Kompressor 1",
    type: "custom:scandinavia-flow-arrow",
    style: { left: "36.59%", top: "35.82%" },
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
    title: "Elpatron 1",
    style: { left: "48.80%", top: "35.76%" },
    type: "custom:scandinavia-heater-indicator",
  },
  {
    entity: "binary_sensor.vp_vxv_vvb",
    title: "Växelventil varmvatten",
    style: { left: "60.03%", top: "35.76%" },
    type: "custom:scandinavia-valve-indicator",
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_rad_shunt1_cp",
      "Radiatorpump",
      "85.68%",
      "17.01%",
      "90deg",
    ),
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_cp_kbp1_on",
      "Köldbärarpump",
      "20.96%",
      "52.96%",
      "270deg",
    ),
  },
  {
    ...pumpStateIcon(
      "binary_sensor.vp_cp",
      "Värmepumpens cirkulationspump",
      "54.95%",
      "35.82%",
      "90deg",
    ),
  },
  {
    entity: "sensor.vp_varme_sekundar_fl_bor",
    style: { left: "90%", top: "1%" },
    type: "state-label",
  },
].map((element) => element.type === "state-label"
  ? { ...element, style: { ...element.style, color: "#111111" } }
  : element);

const enableEntityMoreInfo = (element) => {
  element.setAttribute("role", "button");
  element.tabIndex = 0;
  element.onclick = () => {
    element.dispatchEvent(new CustomEvent("hass-more-info", {
      detail: { entityId: element.config.entity },
      bubbles: true,
      composed: true,
    }));
  };
  element.onkeydown = (event) => {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      element.click();
    }
  };
};

class ScandinaviaFlowArrow extends HTMLElement {
  setConfig(config) {
    if (!config || typeof config.entity !== "string" || !config.entity) {
      throw new Error("Flödespilens entitet måste anges.");
    }
    this.config = config;
    this.style.display = "block";
    this.style.width = "2.6%";
    this.style.aspectRatio = "1";
    this.innerHTML = `
      <svg viewBox="0 0 24 24" style="display:block;width:100%;height:100%" aria-hidden="true">
        <path d="M3 4 Q-2 12 3 20 L23 14 L23 10 Z" fill="currentColor"></path>
      </svg>`;
    this.setAttribute("aria-label", config.title || config.entity);
    enableEntityMoreInfo(this);
  }

  set hass(hass) {
    if (!this.config) return;
    const state = hass.states[this.config.entity];
    this.style.color = state && state.state === "on" ? "#4caf50" : "#808080";
  }
}

class ScandinaviaHeaterIndicator extends HTMLElement {
  setConfig(config) {
    if (!config || typeof config.entity !== "string" || !config.entity) {
      throw new Error("Elpatronens entitet måste anges.");
    }
    this.config = config;
    this.style.display = "block";
    this.style.width = "2.34%";
    this.style.aspectRatio = "1";
    this.style.mixBlendMode = "multiply";
    enableEntityMoreInfo(this);
  }

  set hass(hass) {
    if (!this.config) return;
    const state = hass.states[this.config.entity]?.state;
    const status = state === "on" ? "i drift" : state === "off" ? "av" : "okänd";
    this.style.backgroundColor =
      state === "on" ? "#4caf50" : state === "off" ? "transparent" : "#ffb74d";
    this.setAttribute("aria-label", `${this.config.title || this.config.entity}: ${status}`);
    this.setAttribute("title", `${this.config.title || this.config.entity}: ${status}`);
  }
}

class ScandinaviaValveIndicator extends HTMLElement {
  setConfig(config) {
    if (!config || typeof config.entity !== "string" || !config.entity) {
      throw new Error("Växelventilens entitet måste anges.");
    }
    this.config = config;
    this.style.display = "block";
    this.style.width = "1.30%";
    this.style.aspectRatio = "2 / 3";
    this.innerHTML = `
      <svg viewBox="0 0 20 30" style="display:block;width:100%;height:100%;mix-blend-mode:multiply" aria-hidden="true">
        <polygon points="4.5,3 15.5,3 10,13" fill="var(--valve-upper-color, transparent)"></polygon>
        <polygon points="10,17 4.5,27.5 15.5,27.5" fill="var(--valve-lower-color, transparent)"></polygon>
      </svg>
      <span aria-hidden="true" style="position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:max(100%,24px);height:max(100%,24px);background:transparent"></span>`;
    enableEntityMoreInfo(this);
  }

  set hass(hass) {
    if (!this.config) return;
    const state = hass.states[this.config.entity]?.state;
    this.style.setProperty("--valve-upper-color", state === "off" ? "#4caf50" : "transparent");
    this.style.setProperty("--valve-lower-color", state === "on" ? "#4caf50" : "transparent");
    const status = state === "on" ? "på" : state === "off" ? "av" : "okänd";
    this.setAttribute("aria-label", `${this.config.title || this.config.entity}: ${status}`);
    this.setAttribute("title", `${this.config.title || this.config.entity}: ${status}`);
  }
}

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
        <style>:host { display: block; } #card { container-type: inline-size; }</style>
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

customElements.define("scandinavia-flow-arrow", ScandinaviaFlowArrow);
customElements.define("scandinavia-heater-indicator", ScandinaviaHeaterIndicator);
customElements.define("scandinavia-valve-indicator", ScandinaviaValveIndicator);
customElements.define("scandinavia-heat-pump-card", ScandinaviaHeatPumpCard);
window.customCards = window.customCards || [];
window.customCards.push({
  type: "scandinavia-heat-pump-card",
  name: "Scandinavia 9000 värmepumpsschema",
  description: "Värmepumpens schema med aktuella driftvärden.",
});

class VarmekurvaControlsCard extends HTMLElement {
  setConfig(config = {}) {
    this.config = config;
    this._hasRendered = false;
    this._controlIds = {
      slope: config.lutning_control || "number.vp_vs1_kurva_lutning",
      level: config.niva_control || "number.vp_vs1_kurva_rum_niva",
    };
    this._controlLabels = {
      slope: "Kurvlutning vid 0 °C",
      level: "Rumsnivå / parallellförskjutning",
    };
    this._title = "Manuella kurvinställningar";
    if (!this.shadowRoot) this.attachShadow({ mode: "open" });
  }

  set hass(hass) {
    if (!this.config) return;
    this._hass = hass;
    this._writeMessages ??= {};
    this._pendingControlValues ??= {};
    const controls = Object.entries(this._controlIds)
      .map(([key, entityId]) => ({ entityId, label: this._controlLabels[key] }))
      .filter(({ entityId }) => this._showMissingControls || hass.states[entityId]);
    if (!this._hasRendered || !this.updateControls(controls)) {
      this.render(controls);
    }
  }

  updateControls(controls) {
    const forms = [...this.shadowRoot.querySelectorAll("form.curve-control")];
    if (forms.length !== controls.length ||
        forms.some((form, index) => form.dataset.entityId !== controls[index].entityId)) {
      return false;
    }
    for (const [index, form] of forms.entries()) {
      const { entityId } = controls[index];
      const entity = this._hass.states[entityId];
      const attrs = entity?.attributes || {};
      const unavailable = !entity || ["unknown", "unavailable"].includes(entity.state);
      const input = form.querySelector("input");
      const button = form.querySelector("button");
      const output = form.querySelector("output");
      const value = this._pendingControlValues[entityId] ?? entity?.state ?? "";
      input.min = attrs.min;
      input.max = attrs.max;
      input.step = attrs.step;
      input.disabled = unavailable;
      if (input.value !== String(value)) input.value = value;
      button.disabled = unavailable || this._savingControlIds?.has(entityId);
      output.textContent = this._writeMessages[entityId] || "";
    }
    return true;
  }

  async writeCurveControl(entityId, value) {
    if (!Object.values(this._controlIds).includes(entityId)) {
      throw new Error("Okänt kurvreglage.");
    }
    const entity = this._hass?.states?.[entityId];
    if (!entity || ["unknown", "unavailable"].includes(entity.state)) {
      throw new Error("Aktuellt registervärde är inte tillgängligt.");
    }
    const min = Number(entity.attributes?.min);
    const max = Number(entity.attributes?.max);
    const step = Number(entity.attributes?.step);
    if (!Number.isFinite(value) || !Number.isFinite(min) ||
        !Number.isFinite(max) || !Number.isFinite(step) || step <= 0 ||
        value < min || value > max ||
        Math.abs((value - min) / step - Math.round((value - min) / step)) > 1e-8) {
      throw new Error(`Ange ett värde mellan ${min} och ${max} i steg om ${step}.`);
    }
    await this._hass.callService("number", "set_value", {
      entity_id: entityId,
      value,
    });
  }

  render(controls) {
    const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({
      "&": "&amp;",
      "<": "&lt;",
      ">": "&gt;",
      '"': "&quot;",
      "'": "&#39;",
    })[character]);
    const controlsHtml = controls.length
      ? controls.map(({ entityId, label }) => {
        const entity = this._hass.states[entityId];
        const attrs = entity?.attributes || {};
        const unavailable = !entity || ["unknown", "unavailable"].includes(entity.state);
        const value = this._pendingControlValues[entityId] ?? entity?.state ?? "";
        return `<form class="curve-control" data-entity-id="${escapeHtml(entityId)}">
          <label>${escapeHtml(label)}</label>
          <input type="number" aria-label="${escapeHtml(label)}"
            min="${escapeHtml(attrs.min)}" max="${escapeHtml(attrs.max)}"
            step="${escapeHtml(attrs.step)}" value="${escapeHtml(value)}"
            ${unavailable ? "disabled" : ""}>
          <button type="submit" ${unavailable ? "disabled" : ""}>Spara</button>
          <output aria-live="polite">${escapeHtml(this._writeMessages[entityId] || "")}</output>
        </form>`;
      }).join("")
      : "<p>Manuella reglage saknas. Aktivera direkt Modbus för att styra värmepumpen.</p>";
    this.shadowRoot.innerHTML = `
      <style>
        ha-card { padding: 16px; }
        h2 { font-size: 20px; font-weight: 500; margin: 0 0 6px; }
        p { color: var(--secondary-text-color); font-size: 13px; margin: 5px 0 10px; }
        .curve-control { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 8px 0; }
        .curve-control label { flex: 1 1 180px; }
        .curve-control input { box-sizing: border-box; max-width: 120px; padding: 8px; }
        .curve-control button { padding: 8px 12px; }
        .curve-control output { flex-basis: 100%; color: var(--secondary-text-color); font-size: 12px; }
      </style>
      <ha-card>
        <h2>${escapeHtml(this._title)}</h2>
        ${controlsHtml}
        ${controls.some(({ entityId }) => !this._hass.states[entityId])
          ? "<p>Ett eller flera reglage saknas. Kontrollera direkt Modbus och integrationens version.</p>" : ""}
        ${this._showMissingControls
          ? "<p>Skrivning till knäckpunkterna är ännu inte verifierad på en fysisk värmepump.</p>" : ""}
        ${controls.length
          ? "<p>Skrivningen bekräftas genom återläsning från värmepumpen.</p>" : ""}
      </ha-card>`;
    this.bindControls();
    this._hasRendered = true;
  }

  bindControls() {
    for (const form of this.shadowRoot.querySelectorAll("form.curve-control")) {
      const entityId = form.dataset.entityId;
      const input = form.querySelector("input");
      const button = form.querySelector("button");
      const output = form.querySelector("output");
      input.addEventListener("input", () => {
        this._pendingControlValues[entityId] = input.value;
      });
      form.addEventListener("submit", async (event) => {
        event.preventDefault();
        button.disabled = true;
        this._savingControlIds ??= new Set();
        this._savingControlIds.add(entityId);
        this._writeMessages[entityId] = "Skickar och verifierar…";
        output.textContent = this._writeMessages[entityId];
        try {
          if (input.value.trim() === "") throw new Error("Ange ett värde.");
          await this.writeCurveControl(entityId, Number(input.value));
          this._writeMessages[entityId] = "Sparat och verifierat.";
        } catch (error) {
          this._writeMessages[entityId] = `Sparandet misslyckades: ${error.message}`;
        } finally {
          delete this._pendingControlValues[entityId];
          this._savingControlIds.delete(entityId);
          button.disabled = ["unknown", "unavailable"].includes(
            this._hass.states[entityId]?.state,
          );
          output.textContent = this._writeMessages[entityId];
          this.hass = this._hass;
        }
      });
    }
  }

  getCardSize() { return 2; }
}

customElements.define("varmekurva-controls-card", VarmekurvaControlsCard);

class VarmekurvaBreakpointsCard extends VarmekurvaControlsCard {
  setConfig(config = {}) {
    super.setConfig(config);
    this._title = "Manuella knäckpunkter";
    this._showMissingControls = true;
    this._controlIds = {
      m30: config.m30_control || "number.vp_vs1_kurva_m30",
      m20: config.m20_control || "number.vp_vs1_kurva_m20",
      m10: config.m10_control || "number.vp_vs1_kurva_m10",
      pm0: config.pm0_control || "number.vp_vs1_kurva_pm0",
      p6: config.p6_control || "number.vp_vs1_kurva_p6",
      p12: config.p12_control || "number.vp_vs1_kurva_p12",
    };
    this._controlLabels = {
      m30: "−30 °C ute",
      m20: "−20 °C ute",
      m10: "−10 °C ute",
      pm0: "0 °C ute",
      p6: "+6 °C ute",
      p12: "+12 °C ute",
    };
  }

  getCardSize() { return 5; }
}

customElements.define("varmekurva-breakpoints-card", VarmekurvaBreakpointsCard);

if (typeof window !== "undefined") {
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "varmekurva-controls-card",
    name: "Scandinavia 9000 manuella kurvreglage",
    description: "Separat kort för manuell, verifierad inställning av värmekurvan.",
  });
  window.customCards.push({
    type: "varmekurva-breakpoints-card",
    name: "Scandinavia 9000 knäckpunkter",
    description: "Manuell inställning av värmekurvans sex knäckpunkter.",
  });
}

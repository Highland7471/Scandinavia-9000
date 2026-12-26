"""Register definitions matching the existing CCVPRO 2 YAML installation."""

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Register:
    name: str
    address: int
    kind: Literal["input", "holding", "coil"] = "input"
    data_type: Literal["int16", "uint32"] = "int16"
    scale: float = 0.1
    precision: int = 1
    unit: str | None = "°C"
    state_class: str = "measurement"
    interval: int = 60

    @property
    def count(self) -> int:
        return 2 if self.data_type == "uint32" else 1

    @property
    def entity_id(self) -> str:
        domain = "binary_sensor" if self.kind == "coil" else "sensor"
        return f"{domain}.{self.name.lower().replace('.', '_')}"

    def decode(self, words: list[int]) -> float | int:
        if len(words) != self.count:
            raise ValueError(f"{self.name}: expected {self.count} registers")
        if self.data_type == "uint32":
            value = (words[0] << 16) | words[1]
        else:
            value = words[0] - 65536 if words[0] >= 32768 else words[0]
        scaled = round(value * self.scale, self.precision)
        return int(scaled) if self.precision == 0 else scaled


SENSORS = (
    Register("VP_radiator_stopp", 603, kind="holding"),
    Register("VP_BRINE_IN_TMP", 9),
    Register("VP_BRINE_UT_TMP", 10),
    Register("VP_UTETEMPERATUR", 14),
    Register("VP_UT_TMP", 16),
    Register("VP_IN_TMP", 17),
    Register("VP_VVB_TANK_TMP", 18),
    Register("VP_FRAMLEDNING_TMP", 19),
    Register("VP_RAD_TANK_TMP", 26),
    Register("VP_VVB_HETGAS_TMP", 35),
    Register("VP_SUGGAS_TMP", 36),
    Register("VP_varme_sekundar.fl_bor", 99),
    Register("VP_drifttid_ccv", 199, data_type="uint32", scale=1, precision=0,
             unit="h", state_class="total_increasing"),
    Register("VP_drifttid_kompressor1", 201, data_type="uint32", scale=1,
             precision=0, unit="h", state_class="total_increasing"),
    Register("VP_drifttid_tillsats1", 229, data_type="uint32", scale=1,
             precision=0, unit="h", state_class="total_increasing"),
    Register("VP_antal_starter_kompressor1", 301, data_type="uint32", scale=1,
             precision=0, unit="starter", state_class="total_increasing"),
    Register("VP_VS1_KURVA_LUTNING", 805, kind="holding", scale=1,
             precision=0, unit=None),
    Register("VP_VS1_KURVA_RUM_NIVA", 801, kind="holding"),
    Register("VP_VS1_KURVA_M30", 844, kind="holding"),
    Register("VP_VS1_KURVA_M20", 845, kind="holding"),
    Register("VP_VS1_KURVA_M10", 846, kind="holding"),
    Register("VP_VS1_KURVA_PM0", 847, kind="holding"),
    Register("VP_VS1_KURVA_P6", 848, kind="holding"),
    Register("VP_VS1_KURVA_P12", 849, kind="holding"),
)

BINARY_SENSORS = tuple(
    Register(name, address, kind="coil", scale=1, precision=0, unit=None,
             interval=interval)
    for name, address, interval in (
        ("VP_DRIFT_KP1", 31, 60),
        ("VP_CP_KBP1_ON", 36, 60),
        ("VP_VXV_VVB", 42, 60),
        ("VP_TS1_ELPATRON1", 43, 60),
        ("VP_RAD_SHUNT1_CP", 57, 60),
        ("VP_SUMMA_A_LARM", 71, 60),
        ("VP_SUMMA_B_LARM", 72, 60),
        ("VP_SUMMA_C_LARM", 73, 60),
        ("VP_SUMMA_D_LARM", 74, 60),
        ("VP_SUMMA_E_LARM", 75, 60),
        ("VP_CP", 41, 60),
    )
)

REGISTERS = (*SENSORS, *BINARY_SENSORS)

CURVE_CONTROL_LIMITS = {
    "VP_VS1_KURVA_LUTNING": (30.0, 50.0, 1.0),
    "VP_VS1_KURVA_RUM_NIVA": (15.0, 25.0, 0.1),
    "VP_VS1_KURVA_M30": (-5.0, 5.0, 0.1),
    "VP_VS1_KURVA_M20": (-5.0, 5.0, 0.1),
    "VP_VS1_KURVA_M10": (-5.0, 5.0, 0.1),
    "VP_VS1_KURVA_PM0": (-5.0, 5.0, 0.1),
    "VP_VS1_KURVA_P6": (-5.0, 5.0, 0.1),
    "VP_VS1_KURVA_P12": (-5.0, 5.0, 0.1),
}

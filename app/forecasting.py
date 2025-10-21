from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional

from .cost_model import CostBreakdown


@dataclass
class ScenarioDrivers:
    materials_percent: float = 0.0
    labor_percent: float = 0.0
    overhead_percent: float = 0.0
    other_percent: float = 0.0


@dataclass
class ForecastResult:
    adjusted_materials: float
    adjusted_labor: float
    adjusted_overhead: float
    adjusted_other: float
    adjusted_total: float
    adjusted_cost_per_unit: float

    def to_dict(self) -> Dict[str, float]:
        return {
            "materials": self.adjusted_materials,
            "labor": self.adjusted_labor,
            "overhead": self.adjusted_overhead,
            "other": self.adjusted_other,
            "total": self.adjusted_total,
            "cost_per_unit": self.adjusted_cost_per_unit,
        }


def forecast_with_scenario(
    breakdown: CostBreakdown,
    drivers: Optional[ScenarioDrivers] = None,
) -> ForecastResult:
    drivers = drivers or ScenarioDrivers()

    def apply(base: float, pct: float) -> float:
        return max(0.0, base * (1.0 + pct / 100.0))

    adj_materials = apply(breakdown.total_materials, drivers.materials_percent)
    adj_labor = apply(breakdown.total_labor, drivers.labor_percent)
    adj_overhead = apply(breakdown.total_overhead, drivers.overhead_percent)
    adj_other = apply(breakdown.total_other, drivers.other_percent)

    adj_total = adj_materials + adj_labor + adj_overhead + adj_other
    units = max(1.0, breakdown.units_produced)
    return ForecastResult(
        adjusted_materials=adj_materials,
        adjusted_labor=adj_labor,
        adjusted_overhead=adj_overhead,
        adjusted_other=adj_other,
        adjusted_total=adj_total,
        adjusted_cost_per_unit=adj_total / units,
    )

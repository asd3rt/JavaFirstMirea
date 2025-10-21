from __future__ import annotations

from typing import Dict, Any, List
import io
import pandas as pd

from .cost_model import CostBreakdown
from .forecasting import ForecastResult


def build_processed_workbook(
    original_df: pd.DataFrame,
    breakdown: CostBreakdown,
    scenario: ForecastResult | None,
    suggestions: List[str],
) -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # Original/normalized data
        original_df.to_excel(writer, sheet_name="NormalizedCosts", index=False)

        # Summary sheet
        summary_rows = [
            {"Metric": "Total materials", "Value": breakdown.total_materials},
            {"Metric": "Total labor", "Value": breakdown.total_labor},
            {"Metric": "Total overhead", "Value": breakdown.total_overhead},
            {"Metric": "Total other", "Value": breakdown.total_other},
            {"Metric": "Total cost", "Value": breakdown.total_cost},
            {"Metric": "Units produced", "Value": breakdown.units_produced},
            {"Metric": "Cost per unit", "Value": breakdown.cost_per_unit},
        ]
        pd.DataFrame(summary_rows).to_excel(writer, sheet_name="Summary", index=False)

        # Scenario sheet
        if scenario is not None:
            scenario_rows = [
                {"Metric": "Materials (adj)", "Value": scenario.adjusted_materials},
                {"Metric": "Labor (adj)", "Value": scenario.adjusted_labor},
                {"Metric": "Overhead (adj)", "Value": scenario.adjusted_overhead},
                {"Metric": "Other (adj)", "Value": scenario.adjusted_other},
                {"Metric": "Total (adj)", "Value": scenario.adjusted_total},
                {"Metric": "Cost per unit (adj)", "Value": scenario.adjusted_cost_per_unit},
            ]
            pd.DataFrame(scenario_rows).to_excel(writer, sheet_name="Scenario", index=False)

        # Suggestions
        if suggestions:
            s_df = pd.DataFrame({"Suggestions": suggestions})
            s_df.to_excel(writer, sheet_name="Suggestions", index=False)

    return output.getvalue()


def generate_template_workbook() -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        # Costs sheet
        costs = pd.DataFrame(
            [
                {"Category": "Materials", "Item": "Steel", "Quantity": 100, "Unit_Cost": 2.5},
                {"Category": "Labor", "Item": "Assembly", "Quantity": 20, "Unit_Cost": 10},
                {"Category": "Overhead", "Item": "Electricity", "Quantity": 1, "Unit_Cost": 150},
            ]
        )
        costs.to_excel(writer, sheet_name="Costs", index=False)

        # Meta sheet
        meta = pd.DataFrame(
            [
                {"key": "units_produced", "value": 50},
            ]
        )
        meta.to_excel(writer, sheet_name="Meta", index=False)

        # Helper notes
        notes = pd.DataFrame(
            {
                "Field": ["Category", "Item", "Quantity", "Unit_Cost"],
                "Description": [
                    "One of: Materials, Labor, Overhead (or use Russian equivalents)",
                    "Free text description of the cost item",
                    "Number of units consumed per batch",
                    "Cost per unit (same currency across rows)",
                ],
            }
        )
        notes.to_excel(writer, sheet_name="Notes", index=False)

    return output.getvalue()

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Any, Optional, Tuple
import io
import re

import numpy as np
import pandas as pd


CATEGORY_ALIASES = {
    "materials": ["materials", "material", "материалы", "сырьё", "сырье", "материальные"],
    "labor": ["labor", "labour", "труд", "зарплата", "зп", "оплата труда", "персонал"],
    "overhead": ["overhead", "накладные", "общепроизводственные", "непрямые", "административные"],
}


@dataclass
class CostBreakdown:
    total_materials: float
    total_labor: float
    total_overhead: float
    total_other: float
    total_cost: float
    units_produced: float

    @property
    def cost_per_unit(self) -> float:
        if self.units_produced and self.units_produced > 0:
            return self.total_cost / self.units_produced
        return self.total_cost

    def to_dict(self) -> Dict[str, float]:
        return {
            "materials": self.total_materials,
            "labor": self.total_labor,
            "overhead": self.total_overhead,
            "other": self.total_other,
            "total": self.total_cost,
            "units_produced": self.units_produced,
            "cost_per_unit": self.cost_per_unit,
        }


def _normalize_column_names(columns: pd.Index) -> pd.Index:
    normalized = []
    for c in columns:
        c_str = str(c).strip().lower()
        c_str = re.sub(r"\s+", "_", c_str)
        normalized.append(c_str)
    return pd.Index(normalized)


def _detect_category(value: Any) -> str:
    text = str(value).strip().lower()
    for canonical, aliases in CATEGORY_ALIASES.items():
        for alias in aliases:
            if alias in text:
                return canonical
    return "other"


def _coalesce_number(value: Any) -> float:
    try:
        if pd.isna(value):
            return 0.0
    except Exception:
        pass
    try:
        return float(value)
    except Exception:
        return 0.0


def _load_units_produced(xls: pd.ExcelFile) -> float:
    # Try dedicated sheet first
    for sheet_name in xls.sheet_names:
        if str(sheet_name).strip().lower() in {"meta", "summary", "параметры", "итоги"}:
            df = xls.parse(sheet_name)
            df.columns = _normalize_column_names(df.columns)
            # Two common formats: key-value columns or single-column with two columns
            candidates = [
                ("units_produced", {"units_produced", "units", "qty", "количество_единиц", "объем_выпуска", "выпуск"}),
            ]
            # key-value style
            if set(df.columns) >= {"key", "value"}:
                for _, row in df.iterrows():
                    key = str(row.get("key", "")).strip().lower()
                    val = row.get("value")
                    for canonical, keys in candidates:
                        if key in keys:
                            return max(1.0, _coalesce_number(val))
            # generic 2+ columns, scan
            for _, row in df.iterrows():
                for col in df.columns:
                    key = str(col).lower()
                    val = row.get(col)
                    if key in {"units_produced", "units", "qty", "количество_единиц", "объем_выпуска", "выпуск"}:
                        return max(1.0, _coalesce_number(val))
    return 1.0


def _choose_costs_sheet(xls: pd.ExcelFile) -> str:
    # Prefer explicit sheet names
    for name in xls.sheet_names:
        lname = str(name).strip().lower()
        if lname in {"costs", "затраты", "бюджет", "inputs", "данные"}:
            return name
    # fallback: first sheet
    return xls.sheet_names[0]


def _compute_row_cost(row: pd.Series) -> float:
    # Prefer explicit total columns, else quantity * unit_cost
    for col in ("total", "итого", "сумма"):
        if col in row and pd.notna(row[col]):
            return _coalesce_number(row[col])
    q = 1.0
    p = 0.0
    for qcol in ("quantity", "qty", "количество", "объем", "объём"):
        if qcol in row:
            q = max(0.0, _coalesce_number(row[qcol]))
            break
    for pcol in ("unit_cost", "price", "cost", "цена", "стоимость_за_ед", "стоимость_ед"):
        if pcol in row:
            p = max(0.0, _coalesce_number(row[pcol]))
            break
    if p == 0.0:
        # Maybe only total provided in "стоимость" or "сумма"
        for tcol in ("стоимость",):
            if tcol in row:
                return _coalesce_number(row[tcol])
    return q * p


def parse_excel_and_calculate_breakdown(file_bytes: bytes) -> Tuple[CostBreakdown, pd.DataFrame]:
    xls = pd.ExcelFile(io.BytesIO(file_bytes))
    units_produced = _load_units_produced(xls)

    sheet_name = _choose_costs_sheet(xls)
    df = xls.parse(sheet_name)
    df.columns = _normalize_column_names(df.columns)

    # Best-effort category column
    category_col = None
    for c in ("category", "категория", "вид", "тип"):
        if c in df.columns:
            category_col = c
            break

    # Compute row costs
    if len(df.index) == 0:
        breakdown = CostBreakdown(0.0, 0.0, 0.0, 0.0, 0.0, units_produced)
        return breakdown, df

    row_costs = []
    row_categories = []
    for _, row in df.iterrows():
        cost = _compute_row_cost(row)
        row_costs.append(cost)
        cat_val = row.get(category_col) if category_col else None
        row_categories.append(_detect_category(cat_val))

    df = df.copy()
    df["_row_cost"] = row_costs
    df["_category"] = row_categories

    total_materials = float(df.loc[df["_category"] == "materials", "_row_cost"].sum())
    total_labor = float(df.loc[df["_category"] == "labor", "_row_cost"].sum())
    total_overhead = float(df.loc[df["_category"] == "overhead", "_row_cost"].sum())
    classified_total = total_materials + total_labor + total_overhead
    total_all = float(df["_row_cost"].sum())
    total_other = max(0.0, total_all - classified_total)

    breakdown = CostBreakdown(
        total_materials=total_materials,
        total_labor=total_labor,
        total_overhead=total_overhead,
        total_other=total_other,
        total_cost=total_all,
        units_produced=units_produced,
    )
    return breakdown, df

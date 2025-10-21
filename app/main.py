from __future__ import annotations

import io
from typing import Optional

from fastapi import FastAPI, File, UploadFile, Query
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel

from .cost_model import parse_excel_and_calculate_breakdown
from .forecasting import ScenarioDrivers, forecast_with_scenario
from .suggestions import generate_suggestions
from .excel_io import build_processed_workbook, generate_template_workbook


app = FastAPI(title="Cost Analysis Bot API", version="0.1.0")


class AnalyzeParams(BaseModel):
    materials_percent: float = 0.0
    labor_percent: float = 0.0
    overhead_percent: float = 0.0
    other_percent: float = 0.0
    return_excel: bool = False


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/template")
async def download_template() -> StreamingResponse:
    data = generate_template_workbook()
    return StreamingResponse(
        io.BytesIO(data),
        media_type=(
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ),
        headers={
            "Content-Disposition": "attachment; filename=cost_template.xlsx",
        },
    )


@app.post("/analyze")
async def analyze(
    file: UploadFile = File(...),
    materials_percent: float = Query(0.0),
    labor_percent: float = Query(0.0),
    overhead_percent: float = Query(0.0),
    other_percent: float = Query(0.0),
    return_excel: bool = Query(False),
):
    content = await file.read()

    breakdown, normalized_df = parse_excel_and_calculate_breakdown(content)

    drivers = ScenarioDrivers(
        materials_percent=materials_percent,
        labor_percent=labor_percent,
        overhead_percent=overhead_percent,
        other_percent=other_percent,
    )
    scenario = forecast_with_scenario(breakdown, drivers)

    suggestions = generate_suggestions(breakdown)

    if return_excel:
        wb = build_processed_workbook(normalized_df, breakdown, scenario, suggestions)
        return StreamingResponse(
            io.BytesIO(wb),
            media_type=(
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            ),
            headers={
                "Content-Disposition": "attachment; filename=cost_analysis.xlsx",
            },
        )

    return JSONResponse(
        content={
            "breakdown": breakdown.to_dict(),
            "scenario": scenario.to_dict(),
            "suggestions": suggestions,
        }
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

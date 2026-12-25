"""15-endpoint FastAPI service for smart-city-traffic-conformal-ops-platform."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from pydantic import BaseModel, Field

from ..governance.ledger import AuditLedger

APP_ROOT = Path(__file__).resolve().parents[3]
RESULTS_DIR = APP_ROOT / "results"
ASSETS_DIR = APP_ROOT / "assets"

app = FastAPI(
    title="Smart-City Traffic Conformal Ops API",
    version="1.0.0",
    description="Real-data I-94 traffic forecasting, holiday bug fix & Online ACI P90 API (UCI #492, 0 synthetic rows).",
)


class TrafficHourPayload(BaseModel):
    features: dict[str, float | None] = Field(default_factory=dict)


def _load(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise HTTPException(status_code=503, detail=f"Missing artifact: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _score(payload: TrafficHourPayload) -> dict[str, Any]:
    live = _load(RESULTS_DIR / "live_model.json")
    cols, scl = live["feature_cols"], live["scaler"]
    x_raw = [float(scl["means"][j]) if payload.features.get(c) is None else float(payload.features[c]) for j, c in enumerate(cols)]
    pred = float(live["intercept"])
    contribs = []
    for j, c in enumerate(cols):
        contrib = ((x_raw[j] - float(scl["means"][j])) / float(scl["stds"][j])) * float(live["coef"][j])
        pred += contrib
        contribs.append({"feature": c, "label_es": live["feature_labels_es"][j], "raw_value": round(x_raw[j], 3), "contribution_veh": round(contrib, 2)})
    pred = max(0.0, pred)
    p90 = pred + float(live["q_split_p90_veh"])
    contribs.sort(key=lambda r: abs(r["contribution_veh"]), reverse=True)
    return {
        "predicted_veh": round(pred, 1),
        "split_p90_veh": round(p90, 1),
        "dispatch_managed_lane": bool(p90 >= float(live["congestion_threshold_veh"])),
        "intercept_veh": round(float(live["intercept"]), 2),
        "top_contributions": contribs[:10],
    }


@app.get("/health")
def health() -> dict[str, Any]:
    return {"status": "ok", "service": "smart-city-traffic-conformal-ops-platform", "version": "1.0.0"}


@app.post("/api/v1/forecast")
def forecast_hour(payload: TrafficHourPayload) -> dict[str, Any]:
    r = _score(payload)
    return {k: r[k] for k in ("predicted_veh", "split_p90_veh", "dispatch_managed_lane")}


@app.post("/api/v1/explain")
def explain_hour(payload: TrafficHourPayload) -> dict[str, Any]:
    return _score(payload)


@app.post("/api/v1/dispatch/simulate")
def dispatch_simulate(payload: TrafficHourPayload) -> dict[str, Any]:
    base = _score(payload)
    mod = dict(payload.features)
    mod["is_holiday_fixed"] = 1.0
    hol = _score(TrafficHourPayload(features=mod))
    return {"normal_day": base["predicted_veh"], "normal_p90": base["split_p90_veh"], "holiday_fixed_pred": hol["predicted_veh"], "holiday_fixed_p90": hol["split_p90_veh"], "holiday_dispatch": hol["dispatch_managed_lane"]}


@app.get("/api/v1/benchmark/summary")
def benchmark_summary() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"models_summary": m["models_summary"], "duplicate_lag_trap_2018": m["duplicate_lag_trap_2018"]}


@app.get("/api/v1/backtest/yearly")
def backtest_yearly() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"expanding_backtest": m["expanding_backtest"], "dry_to_severe_shift": m["dry_to_severe_shift"]}


@app.get("/api/v1/leakage/audit")
def leakage_audit() -> dict[str, Any]:
    m = _load(RESULTS_DIR / "metrics.json")
    return {"duplicate_lag_trap_2018": m["duplicate_lag_trap_2018"], "holiday_bug_impact": m["holiday_bug_impact"], "sql_assertions": m["sql_assertions"]}


@app.get("/api/v1/conformal/summary")
def conformal_summary() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["conformal"]


@app.get("/api/v1/dispatch/economics")
def dispatch_economics() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["dispatch_economics"]


@app.get("/api/v1/regimes/audit")
def regimes_audit() -> dict[str, Any]:
    return _load(RESULTS_DIR / "metrics.json")["regime_audit"]


@app.get("/api/v1/ledger/verify")
def ledger_verify() -> dict[str, Any]:
    return AuditLedger(RESULTS_DIR / "audit_ledger.sqlite").verify()


@app.get("/api/v1/dossier.md", response_class=PlainTextResponse)
def dossier_md() -> str:
    p = RESULTS_DIR / "traffic_ops_governance_dossier.md"
    if not p.exists():
        raise HTTPException(status_code=503, detail="Dossier missing.")
    return p.read_text(encoding="utf-8")


@app.get("/api/v1/charts/leakage.png")
def chart_leakage() -> FileResponse:
    return FileResponse(ASSETS_DIR / "traffic_leakage_and_holidays.png", media_type="image/png")


@app.get("/api/v1/charts/conformal.png")
def chart_conformal() -> FileResponse:
    return FileResponse(ASSETS_DIR / "traffic_conformal_and_dispatch.png", media_type="image/png")


@app.get("/api/v1/charts/explain.png")
def chart_explain() -> FileResponse:
    return FileResponse(ASSETS_DIR / "traffic_regimes_and_explain.png", media_type="image/png")

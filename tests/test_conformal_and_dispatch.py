from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_conformal_p90_summary_populated() -> None:
    cf = METRICS["conformal"]
    assert len(cf["summary"]) == 4
    assert len(cf["aci_alpha_trace"]) >= 50
    by_c = {c["method"]: c for c in cf["summary"]}
    assert 80.0 <= by_c["split_conformal_p90"]["coverage_pct"] <= 99.0
    assert 82.0 <= by_c["online_aci_p90"]["coverage_pct"] <= 98.0


def test_dispatch_economics_ml_beats_none_and_fixed() -> None:
    pols = {p["policy"]: p for p in METRICS["dispatch_economics"]["policies"]}
    assert pols["point_gbt"]["total_cost_eur"] < pols["no_dispatch"]["total_cost_eur"]
    assert pols["split_conformal_p90"]["total_cost_eur"] < pols["fixed_rush_schedule"]["total_cost_eur"]


def test_threshold_sweep_populated() -> None:
    assert len(METRICS["dispatch_economics"]["threshold_sweep"]) == 6

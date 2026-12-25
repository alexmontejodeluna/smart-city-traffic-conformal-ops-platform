from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_regime_audit_covers_daytypes_and_weather() -> None:
    ra = METRICS["regime_audit"]
    assert len(ra["by_day_type"]) == 3
    assert len(ra["by_weather"]) >= 5


def test_peak_hour_ridge_additivity() -> None:
    ex = METRICS["example_peak_explanation"]
    total = ex["intercept_veh"] + sum(c["contribution_veh"] for c in ex["contributions"])
    assert abs(total - ex["predicted_veh"]) < 2.0


def test_permutation_importance_top_driver_lag1() -> None:
    top = METRICS["permutation_importance"]["features"][0]
    assert top["mae_increase_mean"] > 100.0

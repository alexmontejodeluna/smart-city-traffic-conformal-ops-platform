from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_causal_gbt_beats_baselines() -> None:
    by_m = {m["model"]: m for m in METRICS["models_summary"]}
    assert by_m["causal_gbt_d3_clean"]["wape_pct"] < by_m["seasonal_lag168h"]["wape_pct"]
    assert by_m["causal_gbt_d3_clean"]["wape_pct"] < by_m["calendar_weather_ridge"]["wape_pct"]
    assert by_m["causal_gbt_d3_clean"]["r2"] > 0.90


def test_holiday_bug_fix_evaluated() -> None:
    hb = METRICS["holiday_bug_impact"]
    assert hb["n_holiday_daytime_2018"] > 50
    assert hb["fixed_mae"] < hb["raw_bug_mae"] + 10.0


def test_sample_week_has_168_hours() -> None:
    wk = METRICS["sample_week_2018"]
    assert len(wk["actual"]) == 168
    assert len(wk["split_p90"]) == 168

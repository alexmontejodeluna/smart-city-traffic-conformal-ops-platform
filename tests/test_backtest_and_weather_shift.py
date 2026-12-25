from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_yearly_expanding_backtest_4years() -> None:
    bt = METRICS["expanding_backtest"]
    assert [r["eval_year"] for r in bt] == [2015, 2016, 2017, 2018]
    assert all(r["gbt_r2"] > 0.85 for r in bt)


def test_dry_to_severe_weather_shift() -> None:
    ws = METRICS["dry_to_severe_shift"]
    assert ws["n_dry_train"] > 10000
    assert ws["n_severe_eval"] > 3000
    assert ws["severe_eval"]["mae"] > 0

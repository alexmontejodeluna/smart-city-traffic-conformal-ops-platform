from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
METRICS = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))


def test_real_dataset_and_four_defects_repaired() -> None:
    assert METRICS["synthetic_rows"] == 0
    assert METRICS["n_bronze_rows"] == 48204
    assert METRICS["n_duplicate_timestamps"] == 7629
    assert METRICS["n_silver_hours"] == 40575
    assert METRICS["n_zero_kelvin_repaired"] == 10
    assert METRICS["n_rain_spikes_repaired"] == 1
    assert METRICS["csv_sha256"] == "749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e"


def test_all_eight_sql_assertions_pass() -> None:
    assert len(METRICS["sql_assertions"]) == 8
    assert all(a["passed"] for a in METRICS["sql_assertions"])


def test_duplicate_lag_trap_documented() -> None:
    trap = METRICS["duplicate_lag_trap_2018"]
    assert trap["exact_duplicate_pairs_2018"] > 100
    assert 0.80 < trap["r2"] < 1.0

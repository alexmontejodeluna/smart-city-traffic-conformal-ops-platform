from __future__ import annotations

import json
import sqlite3
from pathlib import Path

from fastapi.testclient import TestClient

from traffic_ops.api.app import app
from traffic_ops.governance.ledger import AuditLedger
from traffic_ops.pipeline import verify_saved_artifacts

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(app)


def test_verify_saved_artifacts_passes() -> None:
    res = verify_saved_artifacts(ROOT)
    assert res["ok"], res


def test_api_all_15_endpoints() -> None:
    assert client.get("/health").status_code == 200
    payload = json.loads((ROOT / "examples" / "sample_hour_rush_snow.json").read_text(encoding="utf-8"))
    assert client.post("/api/v1/forecast", json=payload).status_code == 200
    assert len(client.post("/api/v1/explain", json=payload).json()["top_contributions"]) == 10
    assert "holiday_fixed_pred" in client.post("/api/v1/dispatch/simulate", json=payload).json()
    for path in (
        "/api/v1/benchmark/summary",
        "/api/v1/backtest/yearly",
        "/api/v1/leakage/audit",
        "/api/v1/conformal/summary",
        "/api/v1/dispatch/economics",
        "/api/v1/regimes/audit",
        "/api/v1/ledger/verify",
        "/api/v1/dossier.md",
        "/api/v1/charts/leakage.png",
        "/api/v1/charts/conformal.png",
        "/api/v1/charts/explain.png",
    ):
        assert client.get(path).status_code == 200, path


def test_ledger_tamper_detection(tmp_path: Path) -> None:
    db = tmp_path / "l.sqlite"
    led = AuditLedger(db)
    led.append("A", {"v": 1}, created_utc="2026-12-25T00:00:00Z")
    led.append("B", {"v": 2}, created_utc="2026-12-25T00:00:01Z")
    assert led.verify()["valid"] is True
    conn = sqlite3.connect(str(db))
    conn.execute("UPDATE ledger_events SET payload_json = '{\"v\":9}' WHERE seq_id = 1")
    conn.commit()
    conn.close()
    bad = led.verify()
    assert bad["valid"] is False and bad["broken_seq_id"] == 1


def test_zero_synthetic_flag_in_metrics() -> None:
    m = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
    assert m["synthetic_rows"] == 0 and m["sqlite_ledger_valid"] is True


def test_ridge_forecast_nonnegative() -> None:
    payload = {"features": {"lag_1h": 50, "lag_2h": 50, "lag_24h": 50, "lag_168h": 50, "is_holiday_fixed": 1}}
    r = client.post("/api/v1/forecast", json=payload)
    assert r.status_code == 200 and r.json()["predicted_veh"] >= 0.0


def test_ledger_has_at_least_60_events() -> None:
    r = client.get("/api/v1/ledger/verify").json()
    assert r["valid"] is True and r["rows"] >= 60

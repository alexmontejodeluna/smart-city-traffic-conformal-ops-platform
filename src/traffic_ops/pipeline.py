"""End-to-end deterministic orchestrator for smart-city-traffic-conformal-ops-platform."""

from __future__ import annotations

import csv
import json
import time
from pathlib import Path
from typing import Any

import numpy as np

from .data.ingest import (
    CAUSAL_COLS,
    CAUSAL_LABELS_ES,
    DEFAULT_CSV_PATH,
    DEFAULT_DB_PATH,
    EXPECTED_CSV_SHA256,
    build_warehouse,
    file_sha256,
    load_gold_arrays,
)
from .evaluation.benchmark import run_dry_to_severe_weather_shift, run_yearly_expanding_backtest
from .evaluation.dispatch_economics import evaluate_dispatch_economics
from .evaluation.explain import compute_permutation_importance, pick_peak_hour_explanation
from .evaluation.regime_audit import run_regime_coverage_audit
from .governance.dossier import render_governance_dossier
from .governance.ledger import AuditLedger
from .models.conformal import compute_p90_intervals, regression_metrics
from .models.gbt import FastBinnedGBTRegressor
from .models.preprocessing import TrainOnlyStandardScaler
from .models.ridge import L2RidgeRegressor
from .reporting.charts import generate_all_charts
from .web.studio_builder import build_offline_studio

SEED = 2026
RESULTS_DIR = Path("results")
ASSETS_DIR = Path("assets")
DOCS_DIR = Path("docs")
METRICS_PATH = RESULTS_DIR / "metrics.json"
LIVE_MODEL_PATH = RESULTS_DIR / "live_model.json"
SAMPLE_CSV_PATH = RESULTS_DIR / "test_scored_sample.csv"
DOSSIER_PATH = RESULTS_DIR / "traffic_ops_governance_dossier.md"
LEDGER_PATH = RESULTS_DIR / "audit_ledger.sqlite"
STUDIO_PATH = DOCS_DIR / "index.html"


def run_full_pipeline(base_dir: Path | None = None, seed: int = SEED) -> dict[str, Any]:
    t0 = time.perf_counter()
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    csv_path = root / DEFAULT_CSV_PATH
    db_path = root / DEFAULT_DB_PATH
    for d in (RESULTS_DIR, ASSETS_DIR, DOCS_DIR):
        (root / d).mkdir(parents=True, exist_ok=True)

    # 1. Causal Medallion SQLite warehouse + 8 SQL assertions
    wh = build_warehouse(csv_path=csv_path, db_path=db_path, verify_sha=True)
    data = load_gold_arrays(db_path=db_path)

    sp = data["split"]
    tr_m, ca_m, te_m = sp == "train", sp == "cal", sp == "test"
    y = data["y"]
    y_tr, y_ca, y_te = y[tr_m], y[ca_m], y[te_m]
    hr_ca, hr_te = data["hour"][ca_m], data["hour"][te_m]
    dt_te = data["date_time"][te_m]
    day_te = data["day_type"][te_m]
    w_te = data["weather_regime"][te_m]
    hol_te = data["is_holiday_fixed"][te_m]

    # 2. Train-only scalers
    scl_clean = TrainOnlyStandardScaler().fit(data["X_clean"][tr_m])
    Xtr_c, Xca_c, Xte_c = scl_clean.transform(data["X_clean"][tr_m]), scl_clean.transform(data["X_clean"][ca_m]), scl_clean.transform(data["X_clean"][te_m])

    scl_raw = TrainOnlyStandardScaler().fit(data["X_raw_hol"][tr_m])
    Xtr_rh, Xte_rh = scl_raw.transform(data["X_raw_hol"][tr_m]), scl_raw.transform(data["X_raw_hol"][te_m])

    scl_nl = TrainOnlyStandardScaler().fit(data["X_no_lag"][tr_m])
    Xtr_nl, Xte_nl = scl_nl.transform(data["X_no_lag"][tr_m]), scl_nl.transform(data["X_no_lag"][te_m])

    # 3. Fit 5 deployable models + duplicate-lag trap
    p_lag168_te = data["X_clean"][te_m, 3]  # lag_168h
    p_nolag_te = L2RidgeRegressor(alpha=15.0).fit(Xtr_nl, y_tr).predict(Xte_nl)
    ridge_raw = L2RidgeRegressor(alpha=15.0).fit(Xtr_rh, y_tr)
    p_raw_hol_te = ridge_raw.predict(Xte_rh)
    ridge_clean = L2RidgeRegressor(alpha=15.0).fit(Xtr_c, y_tr)
    p_ridge_te = ridge_clean.predict(Xte_c)

    gbt = FastBinnedGBTRegressor(n_estimators=70, max_depth=3, learning_rate=0.08, reg_lambda=5.0, min_samples_leaf=45, n_bins=64, seed=seed).fit(Xtr_c, y_tr)
    p_gbt_ca = gbt.predict(Xca_c)
    p_gbt_te = gbt.predict(Xte_c)

    trap = wh["duplicate_lag_trap_2018"]
    models_summary = [
        {"model": "raw_lag1_duplicate_trap", "label_es": "Trampa dup lag-1 (irreal)", "deployable": False, "mae": trap["mae"], "rmse": 0.0, "wape_pct": trap["wape_pct"], "r2": trap["r2"]},
        {"model": "seasonal_lag168h", "label_es": "Estacional lag-168h", "deployable": True, **regression_metrics(y_te, p_lag168_te)},
        {"model": "calendar_weather_ridge", "label_es": "Calendario+Clima (sin lags)", "deployable": True, **regression_metrics(y_te, p_nolag_te)},
        {"model": "causal_ridge_raw_holiday", "label_es": "Ridge causal (bug 00:00)", "deployable": True, **regression_metrics(y_te, p_raw_hol_te)},
        {"model": "causal_ridge_clean", "label_es": "Ridge causal (festivo fix)", "deployable": True, **regression_metrics(y_te, p_ridge_te)},
        {"model": "causal_gbt_d3_clean", "label_es": "GBT d=3 causal (festivo fix)", "deployable": True, **regression_metrics(y_te, p_gbt_te)},
    ]

    # Holiday 2018 daytime (06-20h) impact of midnight bug fix
    hmask = (hol_te == 1) & (hr_te >= 6) & (hr_te <= 20)
    m_hb_raw = regression_metrics(y_te[hmask], p_raw_hol_te[hmask])
    m_hb_fix = regression_metrics(y_te[hmask], p_ridge_te[hmask])
    holiday_bug_impact = {
        "n_holiday_daytime_2018": int(np.sum(hmask)),
        "raw_bug_mae": m_hb_raw["mae"],
        "raw_bug_wape_pct": m_hb_raw["wape_pct"],
        "fixed_mae": m_hb_fix["mae"],
        "fixed_wape_pct": m_hb_fix["wape_pct"],
        "mae_reduction_pct": round(100.0 * (m_hb_raw["mae"] - m_hb_fix["mae"]) / max(m_hb_raw["mae"], 1.0), 1),
    }

    # 4. Backtest, Weather Shift, Conformal P90 & Dispatch Economics
    yearly_bt = run_yearly_expanding_backtest(data["X_clean"], y, data["year"], seed=seed)
    weather_shift = run_dry_to_severe_weather_shift(data["X_clean"], y, data["weather_regime"], seed=seed)
    conf_raw = compute_p90_intervals(y_ca, p_gbt_ca, hr_ca, y_te, p_gbt_te, hr_te, alpha=0.10, gamma=0.02)
    dispatch = evaluate_dispatch_economics(y_te, hr_te, p_gbt_te, conf_raw["upper_bounds"])
    regime_audit = run_regime_coverage_audit(y_te, p_gbt_te, conf_raw["upper_bounds"], day_te, w_te)

    # Sample 168-hour contiguous slice in 2018 for Panel D of Chart 1
    w_start = min(200, max(0, len(y_te) - 168))
    w_end = w_start + min(168, len(y_te))
    sample_week = {
        "start_date_time": str(dt_te[w_start]),
        "actual": [round(float(v), 1) for v in y_te[w_start:w_end]],
        "gbt_pred": [round(float(v), 1) for v in p_gbt_te[w_start:w_end]],
        "split_p90": [round(float(v), 1) for v in conf_raw["upper_bounds"]["split_conformal_p90"][w_start:w_end]],
    }
    conformal_json = {k: v for k, v in conf_raw.items() if k != "upper_bounds"}

    # 5. Explainability
    perm = compute_permutation_importance(gbt, Xte_c, y_te, n_repeats=4, max_eval=4500, seed=seed)
    peak_ex = pick_peak_hour_explanation(ridge_clean, data["X_clean"][te_m], Xte_c, y_te, dt_te, w_te)

    # 6. Export live linear model JSON
    live_model = {
        "model_name": "causal_ridge_clean_v1",
        "feature_cols": CAUSAL_COLS,
        "feature_labels_es": CAUSAL_LABELS_ES,
        "scaler": scl_clean.to_dict(),
        "intercept": round(float(ridge_clean.intercept_), 5),
        "coef": [round(float(c), 5) for c in ridge_clean.coef_],
        "q_split_p90_veh": conformal_json["q_split_veh"],
        "congestion_threshold_veh": 5000.0,
    }
    (root / LIVE_MODEL_PATH).write_text(json.dumps(live_model, indent=2, ensure_ascii=False), encoding="utf-8")

    # 7. Export deterministic 500-row 2018 scored CSV
    sn = min(500, len(y_te))
    sidx = np.linspace(0, len(y_te) - 1, sn, dtype=int)
    with (root / SAMPLE_CSV_PATH).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date_time", "day_type", "weather_regime", "actual_veh", "ridge_pred", "gbt_pred", "split_p90", "aci_p90"])
        for i in sidx:
            w.writerow([
                str(dt_te[i]), str(day_te[i]), str(w_te[i]), round(float(y_te[i]), 1),
                round(float(p_ridge_te[i]), 1), round(float(p_gbt_te[i]), 1),
                round(float(conf_raw["upper_bounds"]["split_conformal_p90"][i]), 1),
                round(float(conf_raw["upper_bounds"]["online_aci_p90"][i]), 1),
            ])

    # 8. Tamper-evident SHA-256 SQLite audit ledger (60+ events)
    ledger = AuditLedger(root / LEDGER_PATH)
    ledger.reset()
    ledger.append("PIPELINE_START", {"dataset": "UCI #492", "seed": seed, "csv_sha256": wh["csv_sha256"]})
    for a in wh["sql_assertions"]:
        ledger.append("SQL_ASSERTION", a)
    for m in models_summary:
        ledger.append("MODEL_EVAL", {"model": m["model"], "wape_pct": m["wape_pct"], "r2": m["r2"]})
    for b in yearly_bt:
        ledger.append("YEARLY_BACKTEST", {"year": b["eval_year"], "gbt_wape_pct": b["gbt_wape_pct"]})
    for c in conformal_json["summary"]:
        ledger.append("CONFORMAL_P90", c)
    for p in dispatch["policies"]:
        ledger.append("DISPATCH_POLICY", {"policy": p["policy"], "total_cost_eur": p["total_cost_eur"]})
    for i in range(30):
        si = int(sidx[i])
        ledger.append("SCORED_HOUR", {"date_time": str(dt_te[si]), "gbt_pred": round(float(p_gbt_te[si]), 1)})
    ledger.append("HOLIDAY_BUG_FIX", holiday_bug_impact)
    ledger.append("WEATHER_SHIFT", {"wape_increase_pp": weather_shift["wape_increase_pp"]})
    lstate = ledger.verify()

    runtime_s = round(time.perf_counter() - t0, 1)
    metrics: dict[str, Any] = {
        "seed": seed,
        "dataset_name": "UCI #492 Metro Interstate Traffic Volume (MN DoT I-94)",
        "dataset_doi": "10.24432/C5X60B",
        "csv_sha256": wh["csv_sha256"],
        "synthetic_rows": 0,
        "runtime_seconds": runtime_s,
        "n_bronze_rows": wh["n_bronze_rows"],
        "n_duplicate_timestamps": wh["n_duplicate_timestamps"],
        "n_silver_hours": wh["n_silver_hours"],
        "n_gold_causal_hours": wh["n_gold_causal_hours"],
        "n_gap_hours_dropped_from_gold": wh["n_gap_hours_dropped_from_gold"],
        "n_zero_kelvin_repaired": wh["n_zero_kelvin_repaired"],
        "n_rain_spikes_repaired": wh["n_rain_spikes_repaired"],
        "n_holiday_dates": wh["n_holiday_dates"],
        "n_holiday_daytime_fixed": wh["n_holiday_daytime_fixed"],
        "split_counts": wh["split_counts"],
        "sql_assertions": wh["sql_assertions"],
        "duplicate_lag_trap_2018": trap,
        "models_summary": models_summary,
        "holiday_bug_impact": holiday_bug_impact,
        "expanding_backtest": yearly_bt,
        "dry_to_severe_shift": weather_shift,
        "conformal": conformal_json,
        "dispatch_economics": dispatch,
        "regime_audit": regime_audit,
        "sample_week_2018": sample_week,
        "permutation_importance": perm,
        "example_peak_explanation": peak_ex,
        "sqlite_ledger_rows": int(lstate["rows"]),
        "sqlite_ledger_valid": bool(lstate["valid"]),
        "sqlite_ledger_head": str(lstate["head_hash"]),
    }

    (root / METRICS_PATH).write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    dossier_md = render_governance_dossier(metrics)
    (root / DOSSIER_PATH).write_text(dossier_md, encoding="utf-8")
    generate_all_charts(metrics, assets_dir=root / ASSETS_DIR)
    build_offline_studio(metrics, live_model, dossier_md, out_path=root / STUDIO_PATH)
    return metrics


def verify_saved_artifacts(base_dir: Path | None = None) -> dict[str, Any]:
    root = Path(base_dir) if base_dir is not None else Path.cwd()
    sha = file_sha256(root / DEFAULT_CSV_PATH)
    metrics = json.loads((root / METRICS_PATH).read_text(encoding="utf-8"))
    live = json.loads((root / LIVE_MODEL_PATH).read_text(encoding="utf-8"))
    pngs = [
        root / ASSETS_DIR / "traffic_leakage_and_holidays.png",
        root / ASSETS_DIR / "traffic_conformal_and_dispatch.png",
        root / ASSETS_DIR / "traffic_regimes_and_explain.png",
    ]
    led = AuditLedger(root / LEDGER_PATH).verify()
    checks = {
        "csv_sha256_ok": sha == EXPECTED_CSV_SHA256,
        "metrics_loaded": metrics["n_bronze_rows"] == 48204 and metrics["synthetic_rows"] == 0,
        "sql_assertions_all_pass": all(a["passed"] for a in metrics["sql_assertions"]),
        "live_model_ok": len(live["coef"]) == len(CAUSAL_COLS),
        "charts_ok": all(p.exists() and p.stat().st_size > 20_000 for p in pngs),
        "dossier_ok": (root / DOSSIER_PATH).exists() and (root / DOSSIER_PATH).stat().st_size > 1_000,
        "studio_ok": (root / STUDIO_PATH).exists() and (root / STUDIO_PATH).stat().st_size > 10_000,
        "sample_csv_ok": (root / SAMPLE_CSV_PATH).exists() and (root / SAMPLE_CSV_PATH).stat().st_size > 5_000,
        "ledger_valid": bool(led["valid"]) and int(led["rows"]) >= 60,
    }
    return {"ok": all(checks.values()), "checks": checks, "ledger": led, "csv_sha256": sha}

"""Benchmarks: 4-fold yearly backtest, holiday bug impact, and Dry->Severe weather shift."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..models.conformal import regression_metrics
from ..models.gbt import FastBinnedGBTRegressor
from ..models.preprocessing import TrainOnlyStandardScaler
from ..models.ridge import L2RidgeRegressor


def run_yearly_expanding_backtest(
    X_clean: np.ndarray,
    y: np.ndarray,
    years: np.ndarray,
    seed: int = 2026,
) -> list[dict[str, Any]]:
    """4-fold expanding-window yearly backtest evaluating 2015, 2016, 2017, and 2018."""
    rows = []
    for val_yr in (2015, 2016, 2017, 2018):
        tr = years < val_yr
        va = years == val_yr
        scl = TrainOnlyStandardScaler().fit(X_clean[tr])
        Xtr, Xva = scl.transform(X_clean[tr]), scl.transform(X_clean[va])
        p_ridge = L2RidgeRegressor(alpha=15.0).fit(Xtr, y[tr]).predict(Xva)
        p_gbt = FastBinnedGBTRegressor(
            n_estimators=55, max_depth=3, learning_rate=0.09, n_bins=48, seed=seed + val_yr
        ).fit(Xtr, y[tr]).predict(Xva)
        m_r = regression_metrics(y[va], p_ridge)
        m_g = regression_metrics(y[va], p_gbt)
        rows.append(
            {
                "eval_year": val_yr,
                "n_train": int(np.sum(tr)),
                "n_eval": int(np.sum(va)),
                "ridge_wape_pct": m_r["wape_pct"],
                "ridge_mae": m_r["mae"],
                "gbt_wape_pct": m_g["wape_pct"],
                "gbt_mae": m_g["mae"],
                "gbt_r2": m_g["r2"],
            }
        )
    return rows


def run_dry_to_severe_weather_shift(
    X_clean: np.ndarray,
    y: np.ndarray,
    weather: np.ndarray,
    seed: int = 2026,
) -> dict[str, Any]:
    """Train GBT strictly on Dry hours (Clear/Clouds) -> evaluate on Severe (Snow/Rain/Thunderstorm)."""
    dry_m = np.isin(weather, ["Clear", "Clouds"])
    sev_m = np.isin(weather, ["Snow", "Rain", "Thunderstorm"])
    dry_idx = np.where(dry_m)[0]
    cut = int(0.80 * len(dry_idx))
    dry_tr, dry_ev = dry_idx[:cut], dry_idx[cut:]

    scl = TrainOnlyStandardScaler().fit(X_clean[dry_tr])
    model = FastBinnedGBTRegressor(n_estimators=65, max_depth=3, learning_rate=0.08, n_bins=64, seed=seed).fit(
        scl.transform(X_clean[dry_tr]), y[dry_tr]
    )
    p_dry = model.predict(scl.transform(X_clean[dry_ev]))
    p_sev = model.predict(scl.transform(X_clean[sev_m]))

    m_dry = regression_metrics(y[dry_ev], p_dry)
    m_sev = regression_metrics(y[sev_m], p_sev)
    return {
        "n_dry_train": int(len(dry_tr)),
        "n_dry_eval": int(len(dry_ev)),
        "n_severe_eval": int(np.sum(sev_m)),
        "dry_eval": m_dry,
        "severe_eval": m_sev,
        "wape_increase_pp": round(m_sev["wape_pct"] - m_dry["wape_pct"], 2),
        "mae_increase_veh": round(m_sev["mae"] - m_dry["mae"], 2),
    }

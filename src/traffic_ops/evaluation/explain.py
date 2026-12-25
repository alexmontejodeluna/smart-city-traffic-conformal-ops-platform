"""Permutation importance (GBT) and exact additive vehicle/h attribution (Ridge)."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..data.ingest import CAUSAL_COLS, CAUSAL_LABELS_ES
from ..models.gbt import FastBinnedGBTRegressor
from ..models.ridge import L2RidgeRegressor


def compute_permutation_importance(
    model: FastBinnedGBTRegressor,
    X_scaled: np.ndarray,
    y: np.ndarray,
    n_repeats: int = 4,
    max_eval: int = 4500,
    seed: int = 2026,
) -> dict[str, Any]:
    rng = np.random.default_rng(seed)
    n = len(y)
    if n > max_eval:
        idx = rng.choice(n, size=max_eval, replace=False)
        X_ev, y_ev = X_scaled[idx].copy(), y[idx].copy()
    else:
        X_ev, y_ev = X_scaled.copy(), y.copy()
    base_mae = float(np.mean(np.abs(y_ev - model.predict(X_ev))))
    rows = []
    for j, col in enumerate(CAUSAL_COLS):
        orig = X_ev[:, j].copy()
        drops = []
        for _ in range(n_repeats):
            X_ev[:, j] = rng.permutation(orig)
            drops.append(float(np.mean(np.abs(y_ev - model.predict(X_ev)))) - base_mae)
        X_ev[:, j] = orig
        rows.append(
            {
                "feature": col,
                "label_es": CAUSAL_LABELS_ES[j],
                "mae_increase_mean": round(float(np.mean(drops)), 2),
                "mae_increase_std": round(float(np.std(drops)), 2),
            }
        )
    rows.sort(key=lambda r: r["mae_increase_mean"], reverse=True)
    return {"n_eval": int(len(y_ev)), "base_mae": round(base_mae, 2), "features": rows}


def pick_peak_hour_explanation(
    ridge: L2RidgeRegressor,
    X_raw_test: np.ndarray,
    X_scaled_test: np.ndarray,
    y_test: np.ndarray,
    dt_test: np.ndarray,
    weather_test: np.ndarray,
) -> dict[str, Any]:
    cands = [i for i in range(len(y_test)) if y_test[i] >= 5200.0 and str(weather_test[i]) in ("Snow", "Rain", "Thunderstorm")]
    idx = int(cands[0]) if cands else int(np.argmax(y_test))
    intercept, contribs = ridge.explain_row(X_scaled_test[idx])
    pred = float(intercept + np.sum(contribs))
    items = [
        {
            "feature": CAUSAL_COLS[j],
            "label_es": CAUSAL_LABELS_ES[j],
            "raw_value": round(float(X_raw_test[idx, j]), 3),
            "contribution_veh": round(float(contribs[j]), 2),
        }
        for j in range(len(CAUSAL_COLS))
    ]
    items.sort(key=lambda r: abs(r["contribution_veh"]), reverse=True)
    return {
        "date_time": str(dt_test[idx]),
        "weather_regime": str(weather_test[idx]),
        "actual_veh": int(round(float(y_test[idx]))),
        "predicted_veh": round(pred, 1),
        "intercept_veh": round(intercept, 2),
        "contributions": items,
    }

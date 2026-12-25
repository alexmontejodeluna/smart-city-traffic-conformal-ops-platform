"""Conditional P90 coverage & error audit across 6 weather regimes and 3 day types."""

from __future__ import annotations

from typing import Any

import numpy as np

from ..data.ingest import DAY_TYPES, WEATHER_REGIMES
from ..models.conformal import regression_metrics


def run_regime_coverage_audit(
    y_test: np.ndarray,
    p_gbt: np.ndarray,
    upper_bounds: dict[str, np.ndarray],
    day_type: np.ndarray,
    weather: np.ndarray,
) -> dict[str, Any]:
    def _slice(keys: tuple[str, ...], arr: np.ndarray) -> list[dict[str, Any]]:
        out = []
        for k in keys:
            m = arr == k
            if int(np.sum(m)) == 0:
                continue
            rm = regression_metrics(y_test[m], p_gbt[m])
            out.append(
                {
                    "slice": k,
                    "n": int(np.sum(m)),
                    "mean_vol": round(float(np.mean(y_test[m])), 1),
                    "mae": rm["mae"],
                    "wape_pct": rm["wape_pct"],
                    "split_p90_cov_pct": round(100.0 * float(np.mean(y_test[m] <= upper_bounds["split_conformal_p90"][m])), 2),
                    "scaled_p90_cov_pct": round(100.0 * float(np.mean(y_test[m] <= upper_bounds["scaled_conformal_p90"][m])), 2),
                    "aci_p90_cov_pct": round(100.0 * float(np.mean(y_test[m] <= upper_bounds["online_aci_p90"][m])), 2),
                }
            )
        return out

    by_day = _slice(DAY_TYPES, day_type)
    by_weather = _slice(WEATHER_REGIMES, weather)
    w_covs = [r["split_p90_cov_pct"] for r in by_weather]
    d_covs = [r["split_p90_cov_pct"] for r in by_day]
    return {
        "by_day_type": by_day,
        "by_weather": by_weather,
        "weather_split_cov_gap_pp": round(max(w_covs) - min(w_covs), 2) if w_covs else 0.0,
        "daytype_split_cov_gap_pp": round(max(d_covs) - min(d_covs), 2) if d_covs else 0.0,
    }

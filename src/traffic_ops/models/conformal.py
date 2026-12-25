"""Regression metrics and P90 upper-bound conformal intervals (Gaussian, Split, Scaled, Online ACI)."""

from __future__ import annotations

from typing import Any

import numpy as np


def regression_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    y = np.asarray(y_true, dtype=np.float64)
    p = np.asarray(y_pred, dtype=np.float64)
    err = y - p
    mae = float(np.mean(np.abs(err)))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    wape = 100.0 * float(np.sum(np.abs(err)) / max(np.sum(np.abs(y)), 1.0))
    ss_res = float(np.sum(err ** 2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r2 = 1.0 - ss_res / max(ss_tot, 1.0)
    return {"mae": round(mae, 2), "rmse": round(rmse, 2), "wape_pct": round(wape, 2), "r2": round(r2, 4)}


def _pinball_upper(y: np.ndarray, u: np.ndarray, q: float = 0.90) -> float:
    d = y - u
    return float(np.mean(np.where(d >= 0.0, q * d, (q - 1.0) * d)))


def _finite_q(scores: np.ndarray, alpha: float) -> float:
    s = np.sort(np.asarray(scores, dtype=np.float64))
    n = len(s)
    k = min(max(int(np.ceil((n + 1) * (1.0 - alpha))), 1), n)
    return float(s[k - 1])


def compute_p90_intervals(
    y_cal: np.ndarray,
    p_cal: np.ndarray,
    hour_cal: np.ndarray,
    y_test: np.ndarray,
    p_test: np.ndarray,
    hour_test: np.ndarray,
    alpha: float = 0.10,
    gamma: float = 0.02,
) -> dict[str, Any]:
    """Compare Gaussian, Split Conformal, Hourly-Scaled Conformal, and Online ACI P90 upper bounds."""
    res_cal = y_cal - p_cal

    # 1. Gaussian parametric P90
    sigma = float(np.std(res_cal))
    q_gauss = 1.2815515655 * sigma
    u_gauss = p_test + q_gauss

    # 2. Split Conformal P90
    q_split = max(0.0, _finite_q(res_cal, alpha))
    u_split = p_test + q_split

    # 3. Hourly-Scaled Conformal P90 (normalized by hour-of-day residual std on cal)
    hr_std = np.full(24, sigma, dtype=np.float64)
    for h in range(24):
        m = hour_cal == h
        if np.sum(m) >= 20:
            hr_std[h] = max(float(np.std(res_cal[m])), 60.0)
    norm_res_cal = res_cal / hr_std[hour_cal]
    q_scaled = max(0.0, _finite_q(norm_res_cal, alpha))
    u_scaled = p_test + q_scaled * hr_std[hour_test]

    # 4. Online Adaptive Conformal Inference (ACI, Gibbs & Candes 2021)
    hist = np.sort(res_cal)
    n_cal = len(hist)
    a_t = float(alpha)
    u_aci = np.empty_like(p_test)
    alpha_trace = np.empty(len(p_test), dtype=np.float64)
    for t in range(len(p_test)):
        a_clip = float(np.clip(a_t, 0.005, 0.45))
        idx = min(max(int(np.ceil((n_cal + 1) * (1.0 - a_clip))) - 1, 0), n_cal - 1)
        q_t = max(0.0, float(hist[idx]))
        u_aci[t] = p_test[t] + q_t
        miss = 1.0 if y_test[t] > u_aci[t] else 0.0
        alpha_trace[t] = a_clip
        a_t = a_t + gamma * (alpha - miss)

    def _sum(name: str, label_es: str, u: np.ndarray) -> dict[str, Any]:
        cov = 100.0 * float(np.mean(y_test <= u))
        return {
            "method": name,
            "label_es": label_es,
            "coverage_pct": round(cov, 2),
            "pinball_p90": round(_pinball_upper(y_test, u, 0.90), 2),
            "avg_headroom_veh": round(float(np.mean(u - p_test)), 1),
        }

    # Downsample ACI alpha trace to 120 points for lightweight plotting
    tr_idx = np.linspace(0, len(alpha_trace) - 1, min(120, len(alpha_trace)), dtype=int)
    return {
        "alpha": alpha,
        "gamma": gamma,
        "q_split_veh": round(q_split, 1),
        "q_gauss_veh": round(q_gauss, 1),
        "q_scaled_norm": round(q_scaled, 3),
        "summary": [
            _sum("gaussian_p90", "Gaussiano P90", u_gauss),
            _sum("split_conformal_p90", "Split Conformal P90", u_split),
            _sum("scaled_conformal_p90", "Scaled Conformal (hora)", u_scaled),
            _sum("online_aci_p90", "Online ACI P90 (γ=0,02)", u_aci),
        ],
        "upper_bounds": {
            "gaussian_p90": u_gauss,
            "split_conformal_p90": u_split,
            "scaled_conformal_p90": u_scaled,
            "online_aci_p90": u_aci,
        },
        "aci_alpha_trace": [round(float(alpha_trace[i]), 4) for i in tr_idx],
    }

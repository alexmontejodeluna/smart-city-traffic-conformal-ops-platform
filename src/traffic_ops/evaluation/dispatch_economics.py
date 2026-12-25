"""Illustrative smart-city managed-lane & incident-response dispatch economics."""

from __future__ import annotations

from typing import Any

import numpy as np

CONGESTION_THRESHOLD = 5000.0
CREW_ACTIVATION_EUR = 180.0   # Illustrative hourly managed-lane/incident crew cost
DELAY_PENALTY_EUR = 950.0     # Illustrative unmitigated severe congestion queue delay (FN)


def _cost(policy: str, label_es: str, y_true: np.ndarray, dispatch: np.ndarray, thresh: float) -> dict[str, Any]:
    y = np.asarray(y_true, dtype=np.float64)
    d = np.asarray(dispatch, dtype=bool)
    sev = y >= thresh
    tp = int(np.sum(d & sev))
    fp = int(np.sum(d & (~sev)))
    fn = int(np.sum((~d) & sev))
    crew_cost = int(np.sum(d)) * CREW_ACTIVATION_EUR
    delay_cost = fn * DELAY_PENALTY_EUR
    total = crew_cost + delay_cost
    rec = 100.0 * tp / max(tp + fn, 1)
    return {
        "policy": policy,
        "label_es": label_es,
        "hours_dispatched": int(np.sum(d)),
        "severe_hours": int(np.sum(sev)),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "catch_rate_pct": round(rec, 1),
        "crew_cost_eur": round(crew_cost, 0),
        "delay_cost_eur": round(delay_cost, 0),
        "total_cost_eur": round(total, 0),
    }


def evaluate_dispatch_economics(
    y_test: np.ndarray,
    hour_test: np.ndarray,
    p_gbt: np.ndarray,
    upper_bounds: dict[str, np.ndarray],
    threshold: float = CONGESTION_THRESHOLD,
) -> dict[str, Any]:
    rush = np.isin(hour_test, [7, 8, 9, 15, 16, 17, 18])
    policies = [
        _cost("no_dispatch", "Sin despliegue (baseline)", y_test, np.zeros_like(y_test, dtype=bool), threshold),
        _cost("fixed_rush_schedule", "Horario fijo (7–9 / 15–18)", y_test, rush, threshold),
        _cost("point_gbt", "GBT puntual (≥ 5.000)", y_test, p_gbt >= threshold, threshold),
        _cost("gaussian_p90", "Gaussiano P90", y_test, upper_bounds["gaussian_p90"] >= threshold, threshold),
        _cost("split_conformal_p90", "Split Conformal P90", y_test, upper_bounds["split_conformal_p90"] >= threshold, threshold),
        _cost("online_aci_p90", "Online ACI P90", y_test, upper_bounds["online_aci_p90"] >= threshold, threshold),
    ]
    base_cost = policies[0]["total_cost_eur"]
    for p in policies:
        p["cost_reduction_pct"] = round(100.0 * (base_cost - p["total_cost_eur"]) / max(base_cost, 1.0), 1)
        p["savings_vs_none_eur"] = round(base_cost - p["total_cost_eur"], 0)

    sweep = []
    for th in (4500.0, 4800.0, 5000.0, 5200.0, 5400.0, 5600.0):
        c_pt = _cost("s", "pt", y_test, p_gbt >= th, th)["total_cost_eur"]
        c_sp = _cost("s", "sp", y_test, upper_bounds["split_conformal_p90"] >= th, th)["total_cost_eur"]
        c_ac = _cost("s", "ac", y_test, upper_bounds["online_aci_p90"] >= th, th)["total_cost_eur"]
        sweep.append({"threshold_veh": int(th), "point_cost_eur": c_pt, "split_p90_cost_eur": c_sp, "aci_p90_cost_eur": c_ac})

    return {
        "n_test_hours": int(len(y_test)),
        "congestion_threshold_veh": threshold,
        "assumptions": {
            "crew_activation_eur": CREW_ACTIVATION_EUR,
            "unmitigated_delay_eur": DELAY_PENALTY_EUR,
            "note": "Illustrative smart-city managed-lane dispatch cost assumptions for pedagogical comparison.",
        },
        "policies": policies,
        "threshold_sweep": sweep,
    }

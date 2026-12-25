"""3 x 180-dpi 4-panel dashboards for smart-city-traffic-conformal-ops-platform."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#CBD5E1",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.facecolor": "#FFFFFF",
        "axes.facecolor": "#F8FAFC",
    }
)

NAVY = "#0F172A"
BLUE = "#2563EB"
TEAL = "#0D9488"
AMBER = "#D97706"
RED = "#DC2626"
PURPLE = "#7C3AED"
SLATE = "#64748B"


def generate_all_charts(metrics: dict[str, Any], assets_dir: Path) -> list[Path]:
    assets_dir = Path(assets_dir)
    assets_dir.mkdir(parents=True, exist_ok=True)
    return [
        _chart_leakage_and_holidays(metrics, assets_dir / "traffic_leakage_and_holidays.png"),
        _chart_conformal_and_dispatch(metrics, assets_dir / "traffic_conformal_and_dispatch.png"),
        _chart_regimes_and_explain(metrics, assets_dir / "traffic_regimes_and_explain.png"),
    ]


def _chart_leakage_and_holidays(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "UCI #492 (48,204 Real I-94 Rows) · Duplicate-Lag Trap, 00:00 Holiday Bug & Causal Forecasting",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "0 synthetic rows | Author: Alejandro Montejo de Luna | 7,629 dupes collapsed, 10× 0 K & 9,831.3 mm/h rain repaired",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: 6-Model WAPE on 2018
    ax = axes[0, 0]
    ms = metrics["models_summary"]
    names = ["Dup-Lag\n(Leak Trap)", "Lag-168h\n(Seasonal)", "Cal+Weather\n(No Lags)", "Ridge\n(00:00 Bug)", "Ridge\n(Clean Fix)", "GBT d=3\n(Clean Fix)"]
    wapes = [r["wape_pct"] for r in ms]
    cols = [RED, SLATE, AMBER, PURPLE, TEAL, BLUE]
    x = np.arange(len(ms))
    bars = ax.bar(x, wapes, color=cols, width=0.60)
    ax.set_ylim(0, max(wapes) * 1.25)
    for b, v in zip(bars, wapes):
        ax.text(b.get_x() + b.get_width() / 2, v + max(wapes) * 0.025, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=7.6)
    ax.set_ylabel("WAPE (%) on 2018 (lower is better)")
    ax.set_title("A. 2018 Benchmark: Duplicate-Lag Trap vs Causal Models", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel B: Holiday Daytime (06-20h) Error Before vs After 00:00 Bug Fix
    ax = axes[0, 1]
    hb = metrics["holiday_bug_impact"]
    xh = np.arange(2)
    hvals = [hb["raw_bug_mae"], hb["fixed_mae"]]
    bh = ax.bar(xh, hvals, color=[RED, TEAL], width=0.46)
    ax.set_ylim(0, max(hvals) * 1.28)
    for b, v, wv in zip(bh, hvals, [hb["raw_bug_wape_pct"], hb["fixed_wape_pct"]]):
        ax.text(b.get_x() + b.get_width() / 2, v + max(hvals) * 0.03, f"{v:.0f} veh/h\n({wv:.1f}% WAPE)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)
    ax.set_xticks(xh)
    ax.set_xticklabels(["Raw UCI #492\n(00:00-only Bug)", "Fixed Holiday\n(Full Day Flag)"], fontsize=9.2, fontweight="bold")
    ax.set_ylabel("MAE on 2018 Daytime Holidays (veh/h)")
    ax.set_title(f"B. Holiday Bug Fix Impact (n={hb['n_holiday_daytime_2018']} hrs, −{hb['mae_reduction_pct']:.1f}% MAE)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel C: 4-Fold Expanding-Window Yearly Backtest (2015-2018)
    ax = axes[1, 0]
    bt = metrics["expanding_backtest"]
    yrs = [str(r["eval_year"]) for r in bt]
    xy = np.arange(len(yrs))
    w = 0.34
    rw = [r["ridge_wape_pct"] for r in bt]
    gw = [r["gbt_wape_pct"] for r in bt]
    b1 = ax.bar(xy - w / 2, rw, width=w, color=TEAL, label="Causal Ridge")
    b2 = ax.bar(xy + w / 2, gw, width=w, color=BLUE, label="Causal GBT d=3")
    mx = max(rw + gw)
    ax.set_ylim(0, mx * 1.30)
    for b, v in list(zip(b1, rw)) + list(zip(b2, gw)):
        ax.text(b.get_x() + b.get_width() / 2, v + mx * 0.025, f"{v:.1f}%", ha="center", va="bottom", fontsize=7.9, fontweight="bold", color=NAVY)
    ax.set_xticks(xy)
    ax.set_xticklabels(yrs, fontsize=9.5, fontweight="bold")
    ax.set_ylabel("WAPE (%)")
    ax.set_title("C. 4-Fold Expanding Yearly Backtest (2015–2018)", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=2, fontsize=8.2, frameon=True, facecolor="white", framealpha=0.95)

    # Panel D: Real 168-Hour 2018 Sample Week vs GBT & Split P90
    ax = axes[1, 1]
    wk = metrics["sample_week_2018"]
    t = np.arange(len(wk["actual"]))
    ax.fill_between(t, wk["gbt_pred"], wk["split_p90"], color=BLUE, alpha=0.22, label="Split Conformal P90")
    ax.plot(t, wk["actual"], color=NAVY, lw=1.6, label="Actual I-94 (veh/h)")
    ax.plot(t, wk["gbt_pred"], color=BLUE, lw=1.4, ls="--", label="GBT d=3 Forecast")
    ax.axhline(5000, color=RED, ls=":", lw=1.3, label="Congestion ≥5,000")
    ax.set_xlabel(f"Hours (Real 2018 week starting {wk['start_date_time'][:10]})")
    ax.set_ylabel("Traffic Volume (veh/h)")
    ax.set_ylim(0, max(max(wk["actual"]), max(wk["split_p90"])) * 1.18)
    ax.set_title("D. Real 168-Hour 2018 Stream with P90 Envelope", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=2, fontsize=7.4, frameon=True, facecolor="white", framealpha=0.94)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _chart_conformal_and_dispatch(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "Conditional P90 Conformal Coverage & Illustrative Managed-Lane Dispatch Economics (2018)",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "Illustrative dispatch costs (€180/h crew vs €950/h congestion ≥5k veh/h) | Author: Alejandro Montejo de Luna",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: Conditional P90 Coverage by Day Type
    ax = axes[0, 0]
    bd = metrics["regime_audit"]["by_day_type"]
    xd = np.arange(len(bd))
    w = 0.25
    sp = [r["split_p90_cov_pct"] for r in bd]
    sc = [r["scaled_p90_cov_pct"] for r in bd]
    ac = [r["aci_p90_cov_pct"] for r in bd]
    b1 = ax.bar(xd - w, sp, width=w, color=BLUE, label="Split P90")
    b2 = ax.bar(xd, sc, width=w, color=TEAL, label="Scaled P90 (hr)")
    b3 = ax.bar(xd + w, ac, width=w, color=PURPLE, label="Online ACI")
    ax.axhline(90.0, color=RED, ls="--", lw=1.5, label="90% target")
    for b, v in list(zip(b1, sp)) + list(zip(b2, sc)) + list(zip(b3, ac)):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.5, f"{v:.1f}", ha="center", va="bottom", fontsize=7.2, fontweight="bold", color=NAVY)
    ax.set_xticks(xd)
    ax.set_xticklabels([r["slice"] for r in bd], fontsize=9.2, fontweight="bold")
    ax.set_ylim(0, 122)
    ax.set_ylabel("Empirical P90 Coverage (%)")
    ax.set_title("A. P90 Coverage by Day Type (Weekday / Weekend / Holiday)", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=4, fontsize=7.3, frameon=True, facecolor="white", framealpha=0.95)

    # Panel B: Conditional P90 Coverage across Weather Regimes
    ax = axes[0, 1]
    bw = metrics["regime_audit"]["by_weather"]
    xw = np.arange(len(bw))
    ws = [r["split_p90_cov_pct"] for r in bw]
    wa = [r["aci_p90_cov_pct"] for r in bw]
    ww = 0.35
    b_s = ax.bar(xw - ww / 2, ws, width=ww, color=BLUE, label="Split P90")
    b_a = ax.bar(xw + ww / 2, wa, width=ww, color=PURPLE, label="Online ACI")
    ax.axhline(90.0, color=RED, ls="--", lw=1.5, label="90% target")
    for b, v in list(zip(b_s, ws)) + list(zip(b_a, wa)):
        ax.text(b.get_x() + b.get_width() / 2, v + 1.4, f"{v:.0f}%", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color=NAVY)
    ax.set_xticks(xw)
    ax.set_xticklabels([r["slice"].replace("Thunderstorm", "Storm").replace("Mist_Fog", "Mist/Fog") for r in bw], fontsize=8.3)
    ax.set_ylim(0, 120)
    ax.set_ylabel("Empirical P90 Coverage (%)")
    ax.set_title("B. P90 Coverage Across 6 Real Weather Regimes (2018)", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper center", ncol=3, fontsize=7.8, frameon=True, facecolor="white", framealpha=0.95)

    # Panel C: Illustrative Managed-Lane Dispatch Cost (€k)
    ax = axes[1, 0]
    pols = metrics["dispatch_economics"]["policies"]
    pn = ["No\nDispatch", "Fixed Rush\n(7–9/15–18)", "Point GBT\n(≥5k)", "Gaussian\nP90", "Split Conf.\nP90", "Online ACI\nP90"]
    costs = [p["total_cost_eur"] / 1000.0 for p in pols]
    reds = [p["cost_reduction_pct"] for p in pols]
    xp = np.arange(len(pols))
    bp = ax.bar(xp, costs, color=[SLATE, AMBER, TEAL, "#6366F1", BLUE, PURPLE], width=0.60)
    ax.set_ylim(0, max(costs) * 1.26)
    for b, v, red in zip(bp, costs, reds):
        lbl = f"€{v:,.0f}k" if red == 0 else f"€{v:,.0f}k\n(−{red:.1f}%)"
        ax.text(b.get_x() + b.get_width() / 2, v + max(costs) * 0.025, lbl, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color=NAVY)
    ax.set_xticks(xp)
    ax.set_xticklabels(pn, fontsize=7.8)
    ax.set_ylabel("Illustrative Total Cost (€k)")
    ax.set_title("C. Managed-Lane Dispatch Cost (2018 Unseen Year)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel D: Congestion Threshold Sensitivity (4,500..5,600 veh/h)
    ax = axes[1, 1]
    sw = metrics["dispatch_economics"]["threshold_sweep"]
    ths = [r["threshold_veh"] for r in sw]
    ax.plot(ths, [r["point_cost_eur"] / 1000.0 for r in sw], "s--", color=TEAL, lw=2.0, label="Point GBT")
    ax.plot(ths, [r["split_p90_cost_eur"] / 1000.0 for r in sw], "o-", color=BLUE, lw=2.3, label="Split P90")
    ax.plot(ths, [r["aci_p90_cost_eur"] / 1000.0 for r in sw], "^-", color=PURPLE, lw=2.0, label="Online ACI P90")
    ax.set_xlabel("Severe Congestion Threshold (veh/h)")
    ax.set_ylabel("Illustrative Total Cost (€k)")
    all_c = [r["point_cost_eur"] / 1000.0 for r in sw] + [r["split_p90_cost_eur"] / 1000.0 for r in sw] + [r["aci_p90_cost_eur"] / 1000.0 for r in sw]
    ax.set_ylim(0, max(all_c) * 1.24)
    ax.set_title("D. Cost Sensitivity vs Congestion Threshold", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white", framealpha=0.95)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path


def _chart_regimes_and_explain(metrics: dict[str, Any], out_path: Path) -> Path:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), dpi=180)
    fig.suptitle(
        "Severe-Weather Shift, Permutation Drivers, Peak-Hour Waterfall & Online ACI Dynamics",
        fontsize=13.3,
        fontweight="bold",
        color=NAVY,
        y=0.975,
    )
    fig.text(
        0.5,
        0.943,
        "Exact Ridge vehicle/h attribution & adaptive miscoverage rate α_t | Author: Alejandro Montejo de Luna",
        ha="center",
        fontsize=8.5,
        color=SLATE,
    )

    # Panel A: Dry -> Severe Weather Shift
    ax = axes[0, 0]
    ws = metrics["dry_to_severe_shift"]
    cats = ["Dry Eval\n(Clear/Clouds)", "Severe Eval\n(Snow/Rain/Storm)"]
    xs = np.arange(2)
    maes = [ws["dry_eval"]["mae"], ws["severe_eval"]["mae"]]
    wapes = [ws["dry_eval"]["wape_pct"], ws["severe_eval"]["wape_pct"]]
    bs = ax.bar(xs, maes, color=[TEAL, RED], width=0.46)
    ax.set_ylim(0, max(maes) * 1.30)
    for b, m, wp in zip(bs, maes, wapes):
        ax.text(b.get_x() + b.get_width() / 2, m + max(maes) * 0.03, f"{m:.1f} veh/h\n({wp:.2f}% WAPE)", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)
    ax.set_xticks(xs)
    ax.set_xticklabels(cats, fontsize=9.2, fontweight="bold")
    ax.set_ylabel("MAE (veh/h)")
    ax.set_title(f"A. Weather Shift Dry→Severe (+{ws['wape_increase_pp']:.2f} pp WAPE)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel B: Top-10 GBT Permutation Importance
    ax = axes[0, 1]
    top = metrics["permutation_importance"]["features"][:10]
    yp = np.arange(len(top))[::-1]
    vals = [r["mae_increase_mean"] for r in top]
    errs = [r["mae_increase_std"] for r in top]
    ax.barh(yp, vals, xerr=errs, height=0.62, color=BLUE, capsize=3, alpha=0.90)
    ax.set_yticks(yp)
    ax.set_yticklabels([r["label_es"][:26] for r in top], fontsize=7.9)
    max_edge = max(v + e for v, e in zip(vals, errs))
    ax.set_xlim(0, max_edge * 1.28)
    for yi, v, e in zip(yp, vals, errs):
        ax.text(v + e + max_edge * 0.025, yi, f"+{v:.1f}", va="center", fontsize=7.6, color=NAVY, fontweight="bold")
    ax.set_xlabel("Mean MAE Increase on Permutation (veh/h)")
    ax.set_title("B. Top-10 Causal Traffic Drivers (GBT d=3, 2018)", fontweight="bold", fontsize=10.3, color=NAVY)

    # Panel C: Real 2018 Peak-Hour Additive Vehicle Waterfall (Ridge)
    ax = axes[1, 0]
    ex = metrics["example_peak_explanation"]
    contribs = ex["contributions"][:8][::-1]
    yc = np.arange(len(contribs))
    cv = [r["contribution_veh"] for r in contribs]
    ax.barh(yc, cv, height=0.60, color=[TEAL if v >= 0 else RED for v in cv], alpha=0.90)
    ax.axvline(0, color=NAVY, lw=1.0)
    ax.set_yticks(yc)
    ax.set_yticklabels([r["label_es"][:26] for r in contribs], fontsize=7.9)
    pad = max(abs(min(cv)), abs(max(cv)), 100.0) * 0.35
    ax.set_xlim(min(cv) - pad, max(cv) + pad)
    for yi, v in zip(yc, cv):
        ha = "left" if v >= 0 else "right"
        off = max(abs(min(cv)), abs(max(cv))) * 0.02 * (1 if v >= 0 else -1)
        ax.text(v + off, yi, f"{v:+.0f}", va="center", ha=ha, fontsize=7.6, color=NAVY, fontweight="bold")
    ax.set_xlabel("Exact Additive Contribution (veh/h vs intercept)")
    ax.set_title(
        f"C. Peak {ex['date_time'][:13]}h ({ex['weather_regime']}) · Actual {ex['actual_veh']:,} / Pred {ex['predicted_veh']:,.0f}",
        fontweight="bold",
        fontsize=9.2,
        color=NAVY,
    )

    # Panel D: Online ACI Dynamic α_t Trajectory over 2018
    ax = axes[1, 1]
    tr = metrics["conformal"]["aci_alpha_trace"]
    xt = np.linspace(0, 100, len(tr))
    ax.plot(xt, tr, color=PURPLE, lw=2.0, label="ACI adaptive α_t")
    ax.axhline(0.10, color=RED, ls="--", lw=1.4, label="Nominal α = 0.10")
    ax.set_xlabel("Progress through unseen 2018 test stream (%)")
    ax.set_ylabel("Effective miscoverage target α_t")
    ax.set_ylim(0, max(max(tr), 0.15) * 1.25)
    ax.set_title("D. Online ACI Adaptive α_t Trajectory (γ = 0.02)", fontweight="bold", fontsize=10.3, color=NAVY)
    ax.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white", framealpha=0.95)

    fig.tight_layout(rect=[0, 0.01, 1, 0.925])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)
    return out_path

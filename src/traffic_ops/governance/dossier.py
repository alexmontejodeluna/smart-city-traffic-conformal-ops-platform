"""Spanish Smart-City Operations & Data Quality Governance dossier generator."""

from __future__ import annotations

from typing import Any


def render_governance_dossier(metrics: dict[str, Any]) -> str:
    lines: list[str] = []
    lines.append("# Dossier de Gobernanza · Smart-City Tráfico I-94, Calidad de Datos y Conformal ACI")
    lines.append("")
    lines.append("**Sistema:** Smart-City Traffic Conformal Ops Platform (`smart-city-traffic-conformal-ops-platform`)  ")
    lines.append("**Autor / Firma técnica:** Alejandro Montejo de Luna  ")
    lines.append(
        f"**Dataset real:** UCI #492 Metro Interstate Traffic (`{metrics['n_bronze_rows']:,}` filas crudas, "
        f"`{metrics['n_duplicate_timestamps']:,}` duplicados colapsados → `{metrics['n_silver_hours']:,}` horas únicas → "
        f"`{metrics['n_gold_causal_hours']:,}` horas Gold causales, **0 filas sintéticas**)."
    )
    lines.append("")
    lines.append(
        "> **Aviso metodológico:** Los costes de activación de carril gestionado (`€180/h`) y retraso por congestión severa "
        "(`€950/h` si `≥ 5.000 veh/h`) son **ilustrativos** para comparación relativa de políticas."
    )
    lines.append("")
    lines.append("## 1. Integridad Medallion SQLite (8 aserciones SQL)")
    lines.append("")
    lines.append("| Aserción SQL | Estado | Observado |")
    lines.append("| --- | --- | --- |")
    for a in metrics["sql_assertions"]:
        lines.append(f"| `{a['assertion']}` | `{'PASS' if a['passed'] else 'FAIL'}` | `{a['observed']}` |")

    lines.append("")
    lines.append("## 2. Comparativa de 6 modelos en 2018 (test no visto)")
    lines.append("")
    lines.append("| Modelo | MAE (veh/h) | RMSE | WAPE (%) | R² |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for m in metrics["models_summary"]:
        lines.append(f"| {m['label_es']} | `{m['mae']:.1f}` | `{m['rmse']:.1f}` | `{m['wape_pct']:.2f}%` | `{m['r2']:.4f}` |")

    hb = metrics["holiday_bug_impact"]
    lines.append("")
    lines.append("## 3. Impacto real del bug de festivos `00:00` (2018 diurno 06–20 h)")
    lines.append("")
    lines.append(
        f"- **`n = {hb['n_holiday_daytime_2018']}` horas festivas diurnas en 2018:** MAE con bug `00:00` **`{hb['raw_bug_mae']:.1f}` veh/h** "
        f"(`WAPE {hb['raw_bug_wape_pct']:.2f}%`) → con `is_holiday_fixed` **`{hb['fixed_mae']:.1f}` veh/h** "
        f"(`WAPE {hb['fixed_wape_pct']:.2f}%`, **`-{hb['mae_reduction_pct']:.1f}%` error**)."
    )

    lines.append("")
    lines.append("## 4. Intervalos P90 y despacho ilustrativo de carril gestionado")
    lines.append("")
    lines.append("| Política | Horas activ. | Catch ≥5k | Coste total (€) | Reducción |")
    lines.append("| --- | ---: | ---: | ---: | ---: |")
    for p in metrics["dispatch_economics"]["policies"]:
        lines.append(
            f"| {p['label_es']} | `{p['hours_dispatched']}` | `{p['catch_rate_pct']:.1f}%` | "
            f"`€{p['total_cost_eur']:,.0f}` | `-{p['cost_reduction_pct']:.1f}%` |"
        )

    ws = metrics["dry_to_severe_shift"]
    lines.append("")
    lines.append("## 5. Deriva climática (`Seco → Severo`) y trazabilidad")
    lines.append("")
    lines.append(
        f"- **Seco (`n={ws['n_dry_eval']}`):** MAE `{ws['dry_eval']['mae']:.1f}`, WAPE `{ws['dry_eval']['wape_pct']:.2f}%` · "
        f"**Severo (`n={ws['n_severe_eval']}`):** MAE `{ws['severe_eval']['mae']:.1f}`, WAPE `{ws['severe_eval']['wape_pct']:.2f}%` (`+{ws['wape_increase_pp']:.2f} pp`)."
    )
    lines.append(
        f"- **Ledger SQLite SHA-256:** `valid = {metrics['sqlite_ledger_valid']}` · `{metrics['sqlite_ledger_rows']}` eventos · "
        f"`head = {metrics['sqlite_ledger_head'][:24]}...`"
    )
    lines.append("")
    lines.append("---")
    lines.append("*Generado automáticamente por `traffic-ops run` · Código MIT © 2026 Alejandro Montejo de Luna*")
    return "\n".join(lines) + "\n"

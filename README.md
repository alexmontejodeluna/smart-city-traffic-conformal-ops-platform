# Smart-City Traffic Conformal Ops Platform (UCI #492 · I-94)

![Python 3.11 / 3.12](https://img.shields.io/badge/Python-3.11%20%7C%203.12-3776AB?logo=python&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)
![Tests: 20/20 passed](https://img.shields.io/badge/pytest-20%2F20%20passed-brightgreen)
![Dataset: UCI #492](https://img.shields.io/badge/Data-UCI%20%23492%20(48%2C204%20rows)-007EC6)
![Zero Synthetic Rows](https://img.shields.io/badge/Synthetic%20rows-0-blueviolet)
![GitHub Pages Studio](https://img.shields.io/badge/Studio-7--Tab%20Offline%20HTML5-orange)

Plataforma educativa e ingeniería de referencia para **predicción horaria causal de tráfico en autopista (6 años reales, I-94)**, **auditoría y reparación de 4 defectos reales de calidad de datos**, **Online Adaptive Conformal Inference (`ACI P90`)** y **despacho operativo de carril gestionado**, construida de extremo a extremo sobre **`48.204` filas reales** (**UCI #492 Metro Interstate Traffic**, `DOI: 10.24432/C5X60B`, **0 filas sintéticas**).

- **Autor:** Alejandro Montejo de Luna
- **Studio interactivo offline (7 pestañas, ES):** https://alexmontejodeluna.github.io/smart-city-traffic-conformal-ops-platform/
- **Guía docente (16 h):** [`docs/guia_docente_16h.md`](docs/guia_docente_16h.md) · **Arquitectura Medallion:** [`docs/arquitectura_medallion_trafico.md`](docs/arquitectura_medallion_trafico.md) · **Rúbrica:** [`docs/rubrica_smartcity_ia.md`](docs/rubrica_smartcity_ia.md)
- **Dossier operativo generado:** [`results/traffic_ops_governance_dossier.md`](results/traffic_ops_governance_dossier.md)

> **Aviso metodológico:** Los costes de activación de carril gestionado (`€180/h`) y penalización por congestión severa (`€950/h` si `≥ 5.000 veh/h`) son **ilustrativos** para docencia y comparación relativa de políticas.

---

## Resumen ejecutivo en cifras verificadas (`results/metrics.json`, `seed=2026`)

| Hallazgo | Valor exacto reproducido | Qué enseña en Smart-City / ingeniería de datos |
| --- | --- | --- |
| **4 defectos reales en Bronze** | `48.204` → **`7.629` duplicados**, **`10` lecturas `0 K`**, **`1` lluvia `9.831,3 mm/h`**, **`61` festivos solo `00:00`** | La calidad de datos real importa más que añadir capas al modelo |
| **Bug festivos `00:00` reparado (`2018`)** | En `n=105` horas festivas diurnas (`06–20 h`): MAE **`598.0 → 447.4 veh/h` (`−25.2%` error, WAPE `18.23% → 13.64%`)** | Corregir un bug de ETL bate cualquier ajuste menor de hiperparámetros |
| **Trampa `lag-1` duplicado (`2018`)** | `1.416` pares duplicados (**`17.81%`** del 2018 crudo); MAE `484.0` / `WAPE 14.84%` / `R² 0.8601` | Mezclar timestamps duplicados invalida cualquier `LAG()` ingenuo |
| **Benchmark causal en 2018 (`n=6.473`)** | `Lag-168h` `10.17%` · `Cal+Clima` `20.30%` · `Ridge` `8.49%` · **`GBT d=3` `5.86%` WAPE (`MAE 195.8 veh/h`, `R² 0.9790`)** | Joins temporales exactos (`−1/−2/−24/−168 h`) evitan saltar huecos de sensores |
| **Backtest anual expansivo (`2015–2018`)** | `GBT d=3` WAPE: **`6.41% / 7.27% / 6.07% / 5.99%`** (`R² 0.9694–0.9779`) | Estabilidad sobresaliente en 4 años consecutivos no vistos |
| **Intervalos P90 (`α=0.10`, `2018`)** | Gaussiano `92.18%` (`+374 veh/h`) · Split **`90.42%`** (`+333`) · Scaled **`90.27%`** (**Pinball `49.03`**) · **Online ACI `90.05%`** | `Online ACI` clava el objetivo nominal y `Scaled` minimiza la pérdida Pinball |
| **Despacho ilustrativo (`≥ 5.000 veh/h`)** | Sin despliegue `€1.457.300` → Horario fijo `€820.260` (`−43.7%`) → GBT puntual `€451.670` (`−69.0%`) → **Online ACI `€400.680` (`−72.5%`, `98.8%` catch)** | Usar la cota superior P90 evita picos no mitigados con coste mínimo |
| **Deriva climática y regímenes** | `Seco → Severo`: WAPE `5.96% → 6.55%` (**`+0.59 pp`**); `Snow` MAE `281.3` (`9.85%`); `Clouds` Split `87.6%` (`88.2%` ACI) | `Online ACI` alinea los 3 tipos de día en **`89.99% / 90.18% / 90.30%`** |
| **Trazabilidad SHA-256** | Ledger SQLite append-only: **`61` eventos encadenados (`valid=True`)** | Integridad verificable (`head 960f121b51cd1474...`) |

---

## English Executive Summary

**Smart-City Traffic Conformal Ops Platform** is an open-source, reproducible **6-year highway forecasting & data-quality engineering platform** built on **`48,204` real I-94 hourly records** (**UCI #492**, `DOI: 10.24432/C5X60B`, **`0` synthetic rows**). It fixes **four genuine real-world ETL defects** before training a single model:

- **4 Real Data Defects Repaired in Medallion SQLite (`8/8` SQL Assertions):** `7,629` multi-weather duplicate timestamps collapsed (`48,204 → 40,575` unique hours; `17.81%` duplicate pairs in raw 2018), `10` physical-impossibility `0 K` dropouts repaired, `1` `9,831.3 mm/h` rain sensor spike repaired, and **`61` midnight-only (`00:00`) holiday flags** propagated across **`747` daytime hours** — cutting **2018 daytime holiday MAE by `−25.2%` (`598.0 → 447.4 veh/h`)**.
- **Exact-Timestamp Causal Forecasting (`2018` unseen, `n=6,473`):** Pure-NumPy histogram-binned depth-3 **`GBT`** hits **`5.86%` WAPE / `195.8 veh/h` MAE / `R² 0.9790`** (`6.41% / 7.27% / 6.07% / 5.99%` across 4-year expanding backtest `2015–2018`), beating `Ridge` (`8.49%`), `lag-168h` (`10.17%`), and `Calendar+Weather` (`20.30%`).
- **Conformal P90 & Illustrative Managed-Lane Dispatch (`≥ 5,000 veh/h`):** **Online ACI (`γ=0.02`)** hits **exact `90.05%` empirical coverage** (`89.99% / 90.18% / 90.30%` across Weekday/Weekend/Holiday), **Scaled Conformal** achieves the lowest Pinball loss (`49.03`), and **Online ACI dispatch** cuts illustrative total cost **`−72.5%` (`€1,457,300 → €400,680`, `98.8%` catch)** vs Fixed Rush-Hour (`€820,260`) and Point GBT (`€451,670`).
- **Full Stack:** **15-endpoint Dockerized FastAPI**, **8-command CLI (`traffic-ops`)**, SHA-256 ledger (`61` rows), **20/20 pytest** (CI `3.11`/`3.12`), 3 × 4-panel 180-dpi dashboards, **16h Spanish curriculum + rubric**, and a **7-tab offline HTML5 Studio**.

---

## Visualizaciones verificadas (180 dpi × 4 paneles)

### 1. Trampa duplicada, bug de festivos `00:00`, backtest `2015–2018` y semana real con P90
![Leakage and Holiday Fix](assets/traffic_leakage_and_holidays.png)

### 2. Cobertura P90 por día/clima, coste de despacho y sensibilidad de umbral
![Conformal Coverage and Dispatch Economics](assets/traffic_conformal_and_dispatch.png)

### 3. Deriva climática, motores causales, hora pico real y trayectoria `α_t` de Online ACI
![Weather Shift and Explainability](assets/traffic_regimes_and_explain.png)

---

## Reproducibilidad local, CLI (`traffic-ops`) y API (`FastAPI`)

```bash
python -m venv .venv
python -m pip install -e ".[dev]"

# Pipeline completo (~8 s en CPU): SQLite causal + 6 modelos + backtest 4 años + 3 PNG + dossier + ledger + Studio
traffic-ops run

# Verificar SHA-256 del CSV oficial, métricas, 3 PNGs, dossier y cadena SQLite SHA-256
traffic-ops verify-saved

# Tests (20/20 en ~1.2 s)
python -m pytest -v
```

- **CLI (`8` comandos):** `run` · `verify-saved` · `forecast-json` · `explain-json` · `dispatch-json` · `audit-csv` · `verify-ledger` · `serve`
- **API REST (`15` endpoints):** `/health` · `/api/v1/forecast` · `/api/v1/explain` · `/api/v1/dispatch/simulate` · `/api/v1/benchmark/summary` · `/api/v1/backtest/yearly` · `/api/v1/leakage/audit` · `/api/v1/conformal/summary` · `/api/v1/dispatch/economics` · `/api/v1/regimes/audit` · `/api/v1/ledger/verify` · `/api/v1/dossier.md` · `/api/v1/charts/{leakage,conformal,explain}.png`

**SHA-256 oficial (`data/raw/metro_interstate_traffic_uci492.csv`):**  
`749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e` (`3.237.208` bytes)

---

## Licencia y atribución

- **Código y material docente:** Licencia MIT © 2026 **Alejandro Montejo de Luna**.
- **Dataset:** John Hogue / MN DoT ATR Station 301, *Metro Interstate Traffic Volume*, UCI Machine Learning Repository `#492` (`DOI: 10.24432/C5X60B`).

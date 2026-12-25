# Dossier de Gobernanza · Smart-City Tráfico I-94, Calidad de Datos y Conformal ACI

**Sistema:** Smart-City Traffic Conformal Ops Platform (`smart-city-traffic-conformal-ops-platform`)  
**Autor / Firma técnica:** Alejandro Montejo de Luna  
**Dataset real:** UCI #492 Metro Interstate Traffic (`48,204` filas crudas, `7,629` duplicados colapsados → `40,575` horas únicas → `33,913` horas Gold causales, **0 filas sintéticas**).

> **Aviso metodológico:** Los costes de activación de carril gestionado (`€180/h`) y retraso por congestión severa (`€950/h` si `≥ 5.000 veh/h`) son **ilustrativos** para comparación relativa de políticas.

## 1. Integridad Medallion SQLite (8 aserciones SQL)

| Aserción SQL | Estado | Observado |
| --- | --- | --- |
| `bronze_rows_48204` | `PASS` | `48204` |
| `duplicate_timestamps_collapsed_7629` | `PASS` | `7629` |
| `silver_unique_hours_40575` | `PASS` | `40575` |
| `zero_kelvin_dropouts_repaired_10` | `PASS` | `10` |
| `rain_spike_9831mm_repaired_1` | `PASS` | `1` |
| `holiday_raw_midnight_only_verified` | `PASS` | `0` |
| `holiday_fixed_propagated_daytime` | `PASS` | `747` |
| `gold_causal_strict_chronology` | `PASS` | `2016-12-31<2017-01-01<2018-01-01` |

## 2. Comparativa de 6 modelos en 2018 (test no visto)

| Modelo | MAE (veh/h) | RMSE | WAPE (%) | R² |
| --- | ---: | ---: | ---: | ---: |
| Trampa dup lag-1 (irreal) | `484.0` | `0.0` | `14.84%` | `0.8601` |
| Estacional lag-168h | `339.7` | `648.8` | `10.17%` | `0.8912` |
| Calendario+Clima (sin lags) | `678.5` | `892.7` | `20.30%` | `0.7941` |
| Ridge causal (bug 00:00) | `285.7` | `396.0` | `8.55%` | `0.9595` |
| Ridge causal (festivo fix) | `283.9` | `389.8` | `8.49%` | `0.9607` |
| GBT d=3 causal (festivo fix) | `195.8` | `285.4` | `5.86%` | `0.9790` |

## 3. Impacto real del bug de festivos `00:00` (2018 diurno 06–20 h)

- **`n = 105` horas festivas diurnas en 2018:** MAE con bug `00:00` **`598.0` veh/h** (`WAPE 18.23%`) → con `is_holiday_fixed` **`447.4` veh/h** (`WAPE 13.64%`, **`-25.2%` error**).

## 4. Intervalos P90 y despacho ilustrativo de carril gestionado

| Política | Horas activ. | Catch ≥5k | Coste total (€) | Reducción |
| --- | ---: | ---: | ---: | ---: |
| Sin despliegue (baseline) | `0` | `0.0%` | `€1,457,300` | `-0.0%` |
| Horario fijo (7–9 / 15–18) | `1897` | `67.1%` | `€820,260` | `-43.7%` |
| GBT puntual (≥ 5.000) | `1459` | `87.0%` | `€451,670` | `-69.0%` |
| Gaussiano P90 | `2229` | `99.2%` | `€413,570` | `-71.6%` |
| Split Conformal P90 | `2131` | `98.8%` | `€401,630` | `-72.4%` |
| Online ACI P90 | `2131` | `98.8%` | `€400,680` | `-72.5%` |

## 5. Deriva climática (`Seco → Severo`) y trazabilidad

- **Seco (`n=4796`):** MAE `203.4`, WAPE `5.96%` · **Severo (`n=7229`):** MAE `209.3`, WAPE `6.55%` (`+0.59 pp`).
- **Ledger SQLite SHA-256:** `valid = True` · `61` eventos · `head = 960f121b51cd14745ec2eeaf...`

---
*Generado automáticamente por `traffic-ops run` · Código MIT © 2026 Alejandro Montejo de Luna*

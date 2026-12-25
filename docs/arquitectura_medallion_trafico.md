# Arquitectura Medallion SQLite (`smart-city-traffic-conformal-ops-platform`)

```text
UCI #492 CSV (3.24 MB, SHA-256 verificado, 0 filas sintéticas)
   ▼
[BRONZE] bronze_traffic (48.204 filas crudas, 2012–2018)
   ├── 7.629 timestamps duplicados (múltiples eventos climáticos/hora)
   ├── 10 temperaturas 0 K (<100 K) + 1 pico lluvia 9.831,3 mm/h
   └── 61 festivos marcados SOLO a las 00:00 (53 fechas reales)
   ▼
[SILVER] silver_hourly_traffic (40.575 horas únicas) + silver_quarantine_anomalies
   ├── Colapso a worst-weather conservando weather_event_count
   └── Propagación is_holiday_fixed a todas las horas del día festivo
   ▼
[GOLD CAUSAL] gold_causal_hourly (EXACT joins datetime(ts, '-1/-2/-24/-168 hour'))
   └── Split estricto: train <= 2016 | cal == 2017 | test == 2018
```

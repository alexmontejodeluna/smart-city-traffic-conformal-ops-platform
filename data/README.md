# Dataset real: Metro Interstate Traffic Volume (UCI ML Repository #492)

- **Fuente canónica:** John Hogue / Minnesota Department of Transportation (MN DoT ATR Station 301, I-94 Westbound entre Minneapolis y St. Paul). UCI Machine Learning Repository `#492` (`DOI: 10.24432/C5X60B`).
- **Archivo intacto:** `data/raw/metro_interstate_traffic_uci492.csv` (`3.237.208` bytes, `-text` en `.gitattributes`)
- **SHA-256 verificado:** `749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e`
- **Filas sintéticas:** **`0`** (`48.204` filas crudas, `2012-10-02 09:00:00` → `2018-09-30 23:00:00`).

## 4 defectos reales auditados y reparados en Silver/Gold
1. **`7.629` timestamps duplicados** (múltiples eventos meteorológicos por hora) → colapsados a `40.575` horas únicas conservando `weather_event_count`, máx. lluvia/nieve y severidad climática.
2. **`10` temperaturas `0 K`** (`temp_k < 100 K`) → reparadas por última hora válida.
3. **`1` pico extremo de lluvia (`9.831,3 mm/h`)** (`2016-07-11 17:00:00`) → reparado a `0.0` con flag `sensor_repaired = 1`.
4. **Bug de festivos solo a medianoche (`00:00`):** las `61` etiquetas originales de festivo (`53` fechas) solo marcaban `00:00`. `is_holiday_fixed` propaga correctamente el festivo a todas las horas del día.

> **Aviso metodológico:** Los costes de activación de carril gestionado (`€180/h`) y retraso por congestión severa (`€950/h` si `≥ 5.000 veh/h`) son **ilustrativos** para docencia y comparación relativa de políticas.

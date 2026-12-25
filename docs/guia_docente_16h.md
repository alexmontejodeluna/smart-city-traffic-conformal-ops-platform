# Guía docente · Smart-City, Series Temporales Causales y Conformal ACI (16 horas)

**Nivel:** FP Superior en IA y Big Data (`Módulos 5072 y 5075`) · Escuela de negocios / Operaciones · Formación ejecutiva.  
**Dataset:** UCI #492 Metro Interstate Traffic (`48.204` filas reales, **0 filas sintéticas**).

| Sesión | Duración | Objetivo | Artefacto |
| --- | ---: | --- | --- |
| **1. Auditoría de 4 defectos reales** | `3 h` | Detectar `7.629` duplicados, `0 K`, `9.831,3 mm/h` y bug festivos `00:00` | `docs/arquitectura_medallion_trafico.md` |
| **2. Joins temporales exactos en SQL** | `2.5 h` | Sustituir `LAG()` ingenuo por `INNER JOIN datetime(ts, '-168 hours')` | `traffic-ops run` |
| **3. Impacto del bug de festivos** | `2.5 h` | Cuantificar la caída de MAE diurno festivo en 2018 | Studio pestañas **1–2** |
| **4. Conformal P90 y Online ACI** | `3 h` | Comparar Gaussiano, Split, Scaled por hora y ACI adaptativo | Studio pestaña **3** |
| **5. Regímenes climáticos y coste** | `2.5 h` | Auditar 6 climas, 3 tipos de día y curva de umbral `4.500–5.600` | Studio pestaña **4** |
| **6. Explicabilidad y micro-defensa** | `2.5 h` | Descomponer una hora pico real en veh/h y defender el dossier | Studio pestañas **5–7** |

# Rúbrica de evaluación y micro-defensa oral (Smart-City IA)

| Criterio | Peso | Insuficiente (0–4) | Adecuado (5–7) | Excelente (8–10) |
| --- | ---: | --- | --- | --- |
| **Calidad de datos y SQL** | `25 %` | Usa los `48.204` registros sin deduplicar ni reparar `0 K` | Repara duplicados y sensores extremos | Demuestra con SQL los 4 defectos incluyendo `00:00` festivos |
| **Causalidad temporal** | `25 %` | Usa `LAG()` por índice saltando huecos de meses | Hace split anual cronológico | Explica los exact joins `-1/-2/-24/-168 h` y el trap `lag-1` duplicado |
| **Conformal P90 y ACI** | `25 %` | Evalúa solo MAE/WAPE puntual | Calcula Split P90 global | Audita cobertura condicional por clima/día y trayectoria `α_t` de ACI |
| **Despacho operativo** | `25 %` | No separa costes ilustrativos de reales | Compara 6 políticas | Justifica la curva `4.500–5.600` veh/h y explica una hora pico real |

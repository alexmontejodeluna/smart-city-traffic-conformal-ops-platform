"""Causal Medallion SQLite warehouse for UCI #492 Metro Interstate Traffic (48,204 raw rows)."""

from __future__ import annotations

import csv
import hashlib
import math
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np

EXPECTED_CSV_SHA256 = "749c90d720360a4215bb15345526073c079ba4cc95e3fa558796d083f85fce9e"
DEFAULT_CSV_PATH = Path("data/raw/metro_interstate_traffic_uci492.csv")
DEFAULT_DB_PATH = Path("results/traffic_warehouse.sqlite")

# 20 strictly causal features
CAUSAL_COLS: list[str] = [
    # Causal Traffic Lags (6)
    "lag_1h",
    "lag_2h",
    "lag_24h",
    "lag_168h",
    "delta_1h_2h",
    "ratio_1h_168h",
    # Calendar & Repaired Holiday (7)
    "hour_sin",
    "hour_cos",
    "hour_sin2",
    "hour_cos2",
    "is_weekend",
    "is_rush_hour",
    "is_holiday_fixed",
    # Clean Weather & Multi-Event Severity (7)
    "temp_c",
    "rain_1h_clean",
    "snow_1h_clean",
    "clouds_all",
    "is_precip",
    "is_snow_or_storm",
    "weather_event_count",
]

CAUSAL_LABELS_ES: list[str] = [
    "Tráfico t−1h",
    "Tráfico t−2h",
    "Tráfico t−24h",
    "Tráfico t−168h (sem.)",
    "Inercia (t−1h − t−2h)",
    "Ratio (t−1h / t−168h)",
    "Hora sen(2πh/24)",
    "Hora cos(2πh/24)",
    "Hora sen(4πh/24)",
    "Hora cos(4πh/24)",
    "Fin de semana",
    "Hora punta (7–9 / 15–18)",
    "Festivo día completo (fix)",
    "Temperatura (°C)",
    "Lluvia limpia (mm/h)",
    "Nieve limpia (mm/h)",
    "Nubosidad (%)",
    "Precipitación (lluvia/nieve)",
    "Nieve o tormenta",
    "Eventos meteo./hora",
]

NO_LAG_COLS: list[str] = CAUSAL_COLS[6:]
RAW_HOLIDAY_COLS: list[str] = [c if c != "is_holiday_fixed" else "is_holiday_raw" for c in CAUSAL_COLS]

WEATHER_REGIMES: tuple[str, ...] = ("Clear", "Clouds", "Rain", "Snow", "Mist_Fog", "Thunderstorm")
DAY_TYPES: tuple[str, ...] = ("Weekday", "Weekend", "Holiday")

# Severity ranking when collapsing duplicate multi-weather timestamps
_WEATHER_PRIORITY: dict[str, int] = {
    "Thunderstorm": 6,
    "Squall": 6,
    "Snow": 5,
    "Rain": 4,
    "Drizzle": 4,
    "Fog": 3,
    "Mist": 3,
    "Haze": 3,
    "Smoke": 3,
    "Dust": 3,
    "Clouds": 2,
    "Clear": 1,
}


def _weather_regime(w_main: str) -> str:
    if w_main in ("Thunderstorm", "Squall"):
        return "Thunderstorm"
    if w_main == "Snow":
        return "Snow"
    if w_main in ("Rain", "Drizzle"):
        return "Rain"
    if w_main in ("Mist", "Haze", "Fog", "Smoke", "Dust"):
        return "Mist_Fog"
    if w_main == "Clouds":
        return "Clouds"
    return "Clear"


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build_warehouse(
    csv_path: Path = DEFAULT_CSV_PATH,
    db_path: Path = DEFAULT_DB_PATH,
    verify_sha: bool = True,
) -> dict[str, Any]:
    csv_path = Path(csv_path)
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    sha = file_sha256(csv_path)
    if verify_sha and sha != EXPECTED_CSV_SHA256:
        raise ValueError(f"UCI #492 SHA-256 mismatch: {sha} != {EXPECTED_CSV_SHA256}")

    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()

    cur.execute(
        """
        CREATE TABLE bronze_traffic (
            row_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date_time TEXT NOT NULL,
            cal_date TEXT NOT NULL,
            year INTEGER NOT NULL,
            hour INTEGER NOT NULL,
            dow INTEGER NOT NULL,
            holiday_raw TEXT NOT NULL,
            temp_k REAL NOT NULL,
            rain_1h REAL NOT NULL,
            snow_1h REAL NOT NULL,
            clouds_all INTEGER NOT NULL,
            weather_main TEXT NOT NULL,
            traffic_volume INTEGER NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE silver_quarantine_anomalies (
            qid INTEGER PRIMARY KEY AUTOINCREMENT,
            date_time TEXT NOT NULL,
            defect_type TEXT NOT NULL,
            raw_value TEXT NOT NULL,
            action_taken TEXT NOT NULL
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE silver_hourly_traffic (
            date_time TEXT PRIMARY KEY,
            cal_date TEXT NOT NULL,
            year INTEGER NOT NULL,
            hour INTEGER NOT NULL,
            dow INTEGER NOT NULL,
            is_holiday_raw INTEGER NOT NULL,
            is_holiday_fixed INTEGER NOT NULL,
            day_type TEXT NOT NULL,
            temp_c REAL NOT NULL,
            rain_1h_clean REAL NOT NULL,
            snow_1h_clean REAL NOT NULL,
            clouds_all REAL NOT NULL,
            weather_regime TEXT NOT NULL,
            weather_event_count INTEGER NOT NULL,
            sensor_repaired INTEGER NOT NULL,
            traffic_volume REAL NOT NULL,
            split TEXT NOT NULL
        )
        """
    )

    bronze_rows: list[tuple[Any, ...]] = []
    holiday_dates: set[str] = set()
    grouped: dict[str, list[dict[str, Any]]] = {}
    anomalies: list[tuple[str, str, str, str]] = []
    zero_k_cnt = 0
    rain_spike_cnt = 0

    with csv_path.open("r", encoding="utf-8", errors="replace") as f:
        reader = csv.DictReader(f)
        for r in reader:
            dt_s = r["date_time"].strip()
            dt = datetime.strptime(dt_s, "%Y-%m-%d %H:%M:%S")
            cdate = dt_s[:10]
            hol = r["holiday"].strip() or "None"
            if hol != "None":
                holiday_dates.add(cdate)
            temp_k = float(r["temp"])
            rain = float(r["rain_1h"])
            snow = float(r["snow_1h"])
            clouds = int(float(r["clouds_all"]))
            w_main = r["weather_main"].strip()
            vol = int(float(r["traffic_volume"]))

            bronze_rows.append((dt_s, cdate, dt.year, dt.hour, dt.weekday(), hol, temp_k, rain, snow, clouds, w_main, vol))
            grouped.setdefault(dt_s, []).append(
                {
                    "date_time": dt_s,
                    "cal_date": cdate,
                    "year": dt.year,
                    "hour": dt.hour,
                    "dow": dt.weekday(),
                    "holiday_raw": hol,
                    "temp_k": temp_k,
                    "rain_1h": rain,
                    "snow_1h": snow,
                    "clouds_all": clouds,
                    "weather_main": w_main,
                    "traffic_volume": vol,
                }
            )

    cur.executemany(
        """
        INSERT INTO bronze_traffic (
            date_time, cal_date, year, hour, dow, holiday_raw,
            temp_k, rain_1h, snow_1h, clouds_all, weather_main, traffic_volume
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        bronze_rows,
    )

    # Collapse duplicates chronologically & repair physical sensor impossibilities
    silver_rows: list[tuple[Any, ...]] = []
    last_valid_temp_k = 285.0
    dup_collapsed_cnt = 0

    for dt_s in sorted(grouped.keys()):
        items = grouped[dt_s]
        ev_cnt = len(items)
        if ev_cnt > 1:
            dup_collapsed_cnt += ev_cnt - 1
            anomalies.append((dt_s, "duplicate_timestamp", str(ev_cnt), f"collapsed_{ev_cnt}_to_1_worst_weather"))

        best_w = max(items, key=lambda x: _WEATHER_PRIORITY.get(x["weather_main"], 0))["weather_main"]
        repaired = 0

        valid_temps = [x["temp_k"] for x in items if x["temp_k"] >= 100.0]
        if valid_temps:
            tk = float(np.median(valid_temps))
            last_valid_temp_k = tk
        else:
            tk = last_valid_temp_k
            zero_k_cnt += len(items)
            repaired = 1
            anomalies.append((dt_s, "zero_kelvin_dropout", str(items[0]["temp_k"]), f"repaired_to_{tk:.2f}K"))

        raw_rains = [x["rain_1h"] for x in items]
        if max(raw_rains) > 200.0:
            rain_spike_cnt += sum(1 for rv in raw_rains if rv > 200.0)
            rain_clean = float(max((rv for rv in raw_rains if rv <= 200.0), default=0.0))
            repaired = 1
            anomalies.append((dt_s, "extreme_rain_spike", str(max(raw_rains)), f"repaired_to_{rain_clean:.2f}mm"))
        else:
            rain_clean = float(max(raw_rains))

        snow_clean = float(max(x["snow_1h"] for x in items))
        clouds_avg = float(np.mean([x["clouds_all"] for x in items]))
        vol_med = float(np.median([x["traffic_volume"] for x in items]))

        hol_raw = 1 if any(x["holiday_raw"] != "None" for x in items) else 0
        cdate = items[0]["cal_date"]
        yr = int(items[0]["year"])
        hr = int(items[0]["hour"])
        dow = int(items[0]["dow"])
        hol_fixed = 1 if cdate in holiday_dates else 0
        day_type = "Holiday" if hol_fixed == 1 else ("Weekend" if dow >= 5 else "Weekday")
        sp = "train" if yr <= 2016 else ("cal" if yr == 2017 else "test")

        silver_rows.append(
            (
                dt_s, cdate, yr, hr, dow,
                hol_raw, hol_fixed, day_type,
                round(tk - 273.15, 3), round(rain_clean, 3), round(snow_clean, 3), round(clouds_avg, 2),
                _weather_regime(best_w), ev_cnt, repaired, vol_med, sp,
            )
        )

    cur.executemany(
        """
        INSERT INTO silver_quarantine_anomalies (date_time, defect_type, raw_value, action_taken)
        VALUES (?, ?, ?, ?)
        """,
        anomalies,
    )
    cur.executemany(
        """
        INSERT INTO silver_hourly_traffic (
            date_time, cal_date, year, hour, dow,
            is_holiday_raw, is_holiday_fixed, day_type,
            temp_c, rain_1h_clean, snow_1h_clean, clouds_all,
            weather_regime, weather_event_count, sensor_repaired, traffic_volume, split
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        silver_rows,
    )

    # Strictly causal Gold view via EXACT timestamp joins (zero gap-jump contamination!)
    cur.execute(
        """
        CREATE TABLE gold_causal_hourly AS
        SELECT
            s.date_time,
            s.cal_date,
            s.year,
            s.hour,
            s.dow,
            s.is_holiday_raw,
            s.is_holiday_fixed,
            s.day_type,
            s.weather_regime,
            s.temp_c,
            s.rain_1h_clean,
            s.snow_1h_clean,
            s.clouds_all,
            CASE WHEN s.weather_regime IN ('Rain','Snow','Thunderstorm') THEN 1.0 ELSE 0.0 END AS is_precip,
            CASE WHEN s.weather_regime IN ('Snow','Thunderstorm') THEN 1.0 ELSE 0.0 END AS is_snow_or_storm,
            CAST(s.weather_event_count AS REAL) AS weather_event_count,
            CASE WHEN s.dow >= 5 THEN 1.0 ELSE 0.0 END AS is_weekend,
            CASE WHEN s.hour IN (7,8,9,15,16,17,18) THEN 1.0 ELSE 0.0 END AS is_rush_hour,
            l1.traffic_volume AS lag_1h,
            l2.traffic_volume AS lag_2h,
            l24.traffic_volume AS lag_24h,
            l168.traffic_volume AS lag_168h,
            (l1.traffic_volume - l2.traffic_volume) AS delta_1h_2h,
            (l1.traffic_volume / MAX(l168.traffic_volume, 100.0)) AS ratio_1h_168h,
            s.traffic_volume,
            s.split
        FROM silver_hourly_traffic s
        INNER JOIN silver_hourly_traffic l1   ON l1.date_time   = datetime(s.date_time, '-1 hour')
        INNER JOIN silver_hourly_traffic l2   ON l2.date_time   = datetime(s.date_time, '-2 hours')
        INNER JOIN silver_hourly_traffic l24  ON l24.date_time  = datetime(s.date_time, '-24 hours')
        INNER JOIN silver_hourly_traffic l168 ON l168.date_time = datetime(s.date_time, '-168 hours')
        ORDER BY s.date_time ASC
        """
    )
    conn.commit()

    # 8 mandatory SQL assertions
    b_cnt = int(cur.execute("SELECT COUNT(*) FROM bronze_traffic").fetchone()[0])
    s_cnt = int(cur.execute("SELECT COUNT(*) FROM silver_hourly_traffic").fetchone()[0])
    g_cnt = int(cur.execute("SELECT COUNT(*) FROM gold_causal_hourly").fetchone()[0])
    raw_hol_nonmidnight = int(
        cur.execute("SELECT COUNT(*) FROM bronze_traffic WHERE holiday_raw != 'None' AND hour != 0").fetchone()[0]
    )
    fixed_hol_daytime = int(
        cur.execute("SELECT COUNT(*) FROM silver_hourly_traffic WHERE is_holiday_fixed = 1 AND hour BETWEEN 6 AND 20").fetchone()[0]
    )
    max_tr = str(cur.execute("SELECT MAX(date_time) FROM gold_causal_hourly WHERE split='train'").fetchone()[0])
    min_ca = str(cur.execute("SELECT MIN(date_time) FROM gold_causal_hourly WHERE split='cal'").fetchone()[0])
    max_ca = str(cur.execute("SELECT MAX(date_time) FROM gold_causal_hourly WHERE split='cal'").fetchone()[0])
    min_te = str(cur.execute("SELECT MIN(date_time) FROM gold_causal_hourly WHERE split='test'").fetchone()[0])
    chrono_ok = (max_tr < min_ca) and (max_ca < min_te)

    # Naive un-deduplicated Bronze 2018 duplicate-lag trap (exact row-shift on raw Bronze)
    b2018 = cur.execute(
        "SELECT date_time, traffic_volume FROM bronze_traffic ORDER BY row_id"
    ).fetchall()
    prev_v = None
    trap_y: list[float] = []
    trap_p: list[float] = []
    exact_dup_2018 = 0
    prev_dt = None
    for dt_s, vol in b2018:
        if prev_v is not None and dt_s[:4] == "2018":
            trap_y.append(float(vol))
            trap_p.append(float(prev_v))
            if dt_s == prev_dt:
                exact_dup_2018 += 1
        prev_v = vol
        prev_dt = dt_s

    split_counts = {
        str(r[0]): {"n": int(r[1]), "mean_vol": round(float(r[2]), 1)}
        for r in cur.execute("SELECT split, COUNT(*), AVG(traffic_volume) FROM gold_causal_hourly GROUP BY split").fetchall()
    }
    conn.close()

    sql_assertions = [
        {"assertion": "bronze_rows_48204", "passed": b_cnt == 48204, "observed": b_cnt},
        {"assertion": "duplicate_timestamps_collapsed_7629", "passed": (b_cnt - s_cnt) == 7629, "observed": b_cnt - s_cnt},
        {"assertion": "silver_unique_hours_40575", "passed": s_cnt == 40575, "observed": s_cnt},
        {"assertion": "zero_kelvin_dropouts_repaired_10", "passed": zero_k_cnt == 10, "observed": zero_k_cnt},
        {"assertion": "rain_spike_9831mm_repaired_1", "passed": rain_spike_cnt == 1, "observed": rain_spike_cnt},
        {"assertion": "holiday_raw_midnight_only_verified", "passed": raw_hol_nonmidnight == 0, "observed": raw_hol_nonmidnight},
        {"assertion": "holiday_fixed_propagated_daytime", "passed": fixed_hol_daytime > 500, "observed": fixed_hol_daytime},
        {"assertion": "gold_causal_strict_chronology", "passed": chrono_ok, "observed": f"{max_tr[:10]}<{min_ca[:10]}<{min_te[:10]}"},
    ]
    if not all(a["passed"] for a in sql_assertions):
        raise RuntimeError(f"SQL assertion failure: {sql_assertions}")

    # Compute exact duplicate-lag trap metrics
    ty, tp = np.array(trap_y), np.array(trap_p)
    trap_mae = float(np.mean(np.abs(ty - tp)))
    trap_wape = 100.0 * float(np.sum(np.abs(ty - tp)) / max(np.sum(np.abs(ty)), 1.0))
    ss_res = float(np.sum((ty - tp) ** 2))
    ss_tot = float(np.sum((ty - np.mean(ty)) ** 2))
    trap_r2 = 1.0 - ss_res / max(ss_tot, 1.0)

    return {
        "csv_sha256": sha,
        "csv_size_bytes": int(csv_path.stat().st_size),
        "n_bronze_rows": b_cnt,
        "n_duplicate_timestamps": b_cnt - s_cnt,
        "n_silver_hours": s_cnt,
        "n_gold_causal_hours": g_cnt,
        "n_gap_hours_dropped_from_gold": s_cnt - g_cnt,
        "n_zero_kelvin_repaired": zero_k_cnt,
        "n_rain_spikes_repaired": rain_spike_cnt,
        "n_holiday_dates": len(holiday_dates),
        "n_holiday_daytime_fixed": fixed_hol_daytime,
        "split_counts": split_counts,
        "sql_assertions": sql_assertions,
        "duplicate_lag_trap_2018": {
            "n_rows": int(len(ty)),
            "exact_duplicate_pairs_2018": exact_dup_2018,
            "duplicate_pct_2018": round(100.0 * exact_dup_2018 / max(len(ty), 1), 2),
            "mae": round(trap_mae, 2),
            "wape_pct": round(trap_wape, 2),
            "r2": round(trap_r2, 4),
        },
    }


def load_gold_arrays(db_path: Path = DEFAULT_DB_PATH) -> dict[str, Any]:
    conn = sqlite3.connect(str(db_path))
    rows = conn.execute(
        """
        SELECT date_time, year, hour, is_holiday_raw, is_holiday_fixed, day_type, weather_regime, split,
               lag_1h, lag_2h, lag_24h, lag_168h, delta_1h_2h, ratio_1h_168h,
               is_weekend, is_rush_hour,
               temp_c, rain_1h_clean, snow_1h_clean, clouds_all, is_precip, is_snow_or_storm, weather_event_count,
               traffic_volume
        FROM gold_causal_hourly
        ORDER BY date_time ASC
        """
    ).fetchall()
    conn.close()

    n = len(rows)
    X_clean = np.empty((n, len(CAUSAL_COLS)), dtype=np.float64)
    X_raw_hol = np.empty((n, len(CAUSAL_COLS)), dtype=np.float64)
    y = np.empty(n, dtype=np.float64)
    year = np.empty(n, dtype=np.int64)
    hour = np.empty(n, dtype=np.int64)
    hol_fixed = np.empty(n, dtype=np.int64)
    dt = np.empty(n, dtype=object)
    day_type = np.empty(n, dtype=object)
    weather = np.empty(n, dtype=object)
    split = np.empty(n, dtype=object)

    for i, r in enumerate(rows):
        dt[i] = str(r[0])
        year[i] = int(r[1])
        hr = int(r[2])
        hour[i] = hr
        hr_raw, hr_fix = float(r[3]), float(r[4])
        hol_fixed[i] = int(r[4])
        day_type[i] = str(r[5])
        weather[i] = str(r[6])
        split[i] = str(r[7])
        ang = 2.0 * math.pi * hr / 24.0
        feats_clean = [
            float(r[8]), float(r[9]), float(r[10]), float(r[11]), float(r[12]), float(r[13]),
            math.sin(ang), math.cos(ang), math.sin(2.0 * ang), math.cos(2.0 * ang),
            float(r[14]), float(r[15]), hr_fix,
            float(r[16]), float(r[17]), float(r[18]), float(r[19]), float(r[20]), float(r[21]), float(r[22]),
        ]
        feats_raw = list(feats_clean)
        feats_raw[12] = hr_raw
        X_clean[i, :] = feats_clean
        X_raw_hol[i, :] = feats_raw
        y[i] = float(r[23])

    return {
        "date_time": dt,
        "year": year,
        "hour": hour,
        "is_holiday_fixed": hol_fixed,
        "day_type": day_type,
        "weather_regime": weather,
        "split": split,
        "X_clean": X_clean,
        "X_raw_hol": X_raw_hol,
        "X_no_lag": X_clean[:, 6:].copy(),
        "y": y,
    }

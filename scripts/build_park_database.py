"""Physically-coupled 90-day (2,160h) zero-carbon park database & operations.json builder.

Models:
1. Meteorological layer: AR(1) cloud cover, solar geometry GHI/DNI, diurnal ambient temp,
   Weibull-like wind speed with synoptic weather regimes (sunny/cloudy/rainy/heatwave/gale).
2. Generation physics:
   - PV single-diode temperature-derated output: P_pv = P_rated * (GHI/1000) * (1 - 0.0042*(T_cell-25)) * eta
   - Wind turbine piecewise cubic power curve (cut-in 3 m/s, rated 11.5 m/s, cut-out 22 m/s)
3. Sub-sector loads: Manufacturing (weekday/weekend shifts), AIDC compute, temp-coupled HVAC, water/aux.
4. Dual-track electricity market & carbon intensity: TOU, DA LMP, RT LMP (endogenous negative prices
   when renewable penetration surges), hourly dynamic grid emission factor.
5. Industrial water quality (COD/NH3-N/NO3-N) and anaerobic biogas recovery coupled to manufacturing load.

Populates data/qingyu_park.db (90 days: 2026-07-11 .. 2026-10-08) and syncs the latest 30 days
(2026-09-09 .. 2026-10-08, 720 hours) into data/operations.json for full backward compatibility.
"""
from __future__ import annotations

import json
import math
import random
from datetime import datetime, timedelta
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.services import park_db

# Pinned signature scenario days inside the latest 30-day window (2026-09-09 .. 2026-10-08)
PINNED_SCENARIOS = {
    "2026-09-18": {
        "code": "heatwave_peak",
        "label": "高温热浪尖峰日",
        "icon": "heatwave",
        "regime": "heatwave",
        "description": "38.5°C 高温驱动暖通制冷激增，晚峰负荷逼近 5 MW 并网红线，触发鲁棒/CVaR 与 AIDC DVFS 削峰。",
        "highlight_metric": "峰值逼近红线 · 38.5°C",
    },
    "2026-09-22": {
        "code": "rainy_low_pv",
        "label": "梅雨弱光低谷日",
        "icon": "rainy",
        "regime": "rainy",
        "description": "强云层遮蔽导致光伏出力骤降逾 70%，检验 P90 可融资性与概率预测不确定性加宽表现。",
        "highlight_metric": "光伏骤降 -72% · 强云覆盖",
    },
    "2026-09-26": {
        "code": "negative_lmp",
        "label": "午间负电价冲击日",
        "icon": "negative_lmp",
        "regime": "sunny",
        "description": "周末产线降载叠加高光强风，午间余电充裕诱发现货负电价 (-0.15 元/kWh)，激活储能满充、PEM 制氢与算力平移。",
        "highlight_metric": "LMP -0.15 元/kWh · 4h 负电价",
    },
    "2026-10-01": {
        "code": "gale_wind",
        "label": "强风夜间大发日",
        "icon": "gale",
        "regime": "gale",
        "description": "11 m/s 持续强风支撑夜间高绿电出力，测试 650 号文反送公网 ≤20% 红线与全钒液流跨昼夜平移。",
        "highlight_metric": "风速 11.4 m/s · 夜间高绿电",
    },
    "2026-10-04": {
        "code": "sunny_peak",
        "label": "晴朗高光基准日",
        "icon": "sunny",
        "regime": "sunny",
        "description": "万里无云、辐照度峰值 920 W/m²，源网荷储协同达到高 24/7 CFE 小时级绿电匹配标杆。",
        "highlight_metric": "GHI 920 W/m² · 高 CFE",
    },
}

ASSETS = [
    {"id": "PV-01", "name": "屋顶分布式光伏阵列", "type": "光伏", "capacity": "5.0 MWp", "zone": "制造片区", "rated_kw": 5000.0, "meta": {"tilt_deg": 24, "temp_coeff": -0.0042, "inverter_eff": 0.975}},
    {"id": "WT-01", "name": "分散式永磁直驱风电", "type": "风电", "capacity": "3.0 MW", "zone": "北部能源站", "rated_kw": 3000.0, "meta": {"cut_in_ms": 3.0, "rated_ms": 11.5, "cut_out_ms": 22.0}},
    {"id": "ESS-01", "name": "构网型共享储能电站", "type": "储能", "capacity": "2 MW / 5 MWh", "zone": "综合能源站", "rated_kw": 2000.0, "meta": {"chemistry": "LFP", "c_rate_max": 0.5, "vsg_inertia_h": 6.0}},
    {"id": "AIDC-01", "name": "零碳液冷智算中心", "type": "算力", "capacity": "1.2 MW IT", "zone": "数字智算区", "rated_kw": 1200.0, "meta": {"pue": 1.18, "liquid_cooling": True, "dvfs_capable": True}},
    {"id": "H2-01", "name": "PEM 质子交换膜制氢站", "type": "氢能", "capacity": "1.0 MW", "zone": "氢电耦合站", "rated_kw": 1000.0, "meta": {"min_load_pct": 20, "kwh_per_kg": 54.0}},
    {"id": "LOAD-01", "name": "零碳精密制造产线集群", "type": "负荷", "capacity": "5.0 MW 接入", "zone": "全园区", "rated_kw": 5000.0, "meta": {"flexible_dr_pct": 12}},
    {"id": "WATER-01", "name": "工业废水资源化与沼气站", "type": "水务", "capacity": "150 m³/h", "zone": "生态处理站", "rated_kw": 380.0, "meta": {"reuse_target_pct": 80, "chp_kw": 180}},
]

ASSUMPTIONS = {
    "grid_kgco2_kwh": 0.58,
    "gas_kgco2_m3": 2.16,
    "factor_note": "演示情景假设，默认口径 0.58 kgCO2/kWh；主数据库同步提供小时级边际排放因子用于 24/7 CFE 与碳敏感分析。",
    "battery_capacity_kwh": 5000,
    "battery_power_kw": 2000,
    "charge_efficiency": 0.95,
    "discharge_efficiency": 0.95,
    "soc_min": 0.2,
    "soc_max": 0.9,
    "soc_initial": 0.5,
    "degradation_cny_kwh": 0.05,
    "export_cny_kwh": 0.25,
    "grid_limit_kw": 5000,
}


def _wind_power_kw(speed_ms: float, rated_kw: float = 3000.0) -> float:
    """Piecewise cubic wind turbine power curve (cut-in 3.0, rated 11.5, cut-out 22.0 m/s)."""
    if speed_ms < 3.0 or speed_ms >= 22.0:
        return 0.0
    if speed_ms >= 11.5:
        return rated_kw
    ratio = (speed_ms - 3.0) / (11.5 - 3.0)
    return rated_kw * (ratio ** 2.65)


def _tou_price(hour: int) -> float:
    if hour in (10, 11, 18, 19, 20, 21):
        return 1.12
    if hour < 7:
        return 0.32
    return 0.68


def build_database(
    seed: int = 42,
    total_days: int = 90,
    db_path: Path | None = None,
    write_operations_json: bool = True,
) -> dict:
    """Generate 90 days (2026-07-11 .. 2026-10-08) of physically coupled data into SQLite & operations.json."""
    rng = random.Random(seed)
    end_date = datetime(2026, 10, 8)
    start_date = end_date - timedelta(days=total_days - 1)

    weather_rows = []
    telemetry_rows = []
    market_rows = []
    export_records = []

    export_cutoff = datetime(2026, 9, 9).strftime("%Y-%m-%d")

    # Markov synoptic weather regime transition across days
    regimes_pool = ["sunny", "sunny", "cloudy", "cloudy", "rainy", "heatwave", "gale"]
    cloud_state = 0.22
    wind_state = 6.2

    for day_idx in range(total_days):
        cur_date = start_date + timedelta(days=day_idx)
        day_str = cur_date.strftime("%Y-%m-%d")
        dow = cur_date.weekday()
        is_weekend = 1 if dow >= 5 else 0

        # Choose regime (pinned scenario days override random draw)
        if day_str in PINNED_SCENARIOS:
            regime = PINNED_SCENARIOS[day_str]["regime"]
        elif day_str == "2026-10-08":
            regime = "sunny"
        else:
            # Seasonal drift: hotter in July/August, breezier in September/October
            if day_idx < 35 and rng.random() < 0.25:
                regime = "heatwave"
            else:
                regime = rng.choice(regimes_pool)

        # Regime base meteorological parameters
        if regime == "sunny":
            target_cloud, base_temp, temp_amp, target_wind = 0.10, 25.0, 6.2, 6.4
        elif regime == "cloudy":
            target_cloud, base_temp, temp_amp, target_wind = 0.48, 23.5, 4.2, 6.8
        elif regime == "rainy":
            target_cloud, base_temp, temp_amp, target_wind = 0.84, 21.0, 2.4, 7.6
        elif regime == "heatwave":
            target_cloud, base_temp, temp_amp, target_wind = 0.14, 31.8, 7.0, 4.4
        else:  # gale
            target_cloud, base_temp, temp_amp, target_wind = 0.36, 22.0, 3.8, 10.6

        # Special boost for pinned negative_lmp day (weekend + bright sun + strong breeze)
        if day_str == "2026-09-26":
            target_cloud, target_wind = 0.05, 9.8
        elif day_str == "2026-09-18":
            base_temp, temp_amp, target_wind = 32.5, 6.6, 3.9
        elif day_str == "2026-10-01":
            target_wind = 11.2
        elif day_str == "2026-09-22":
            target_cloud = 0.88

        for h in range(24):
            ts = cur_date + timedelta(hours=h)
            ts_iso = ts.isoformat() + "+08:00"

            # AR(1) cloud cover & wind speed
            cloud_state = max(0.02, min(0.96, 0.55 * cloud_state + 0.45 * target_cloud + rng.uniform(-0.08, 0.08)))
            wind_diurnal = 1.15 * math.sin((h - 14) / 24.0 * 2.0 * math.pi)
            wind_state = max(1.2, min(19.5, 0.60 * wind_state + 0.40 * (target_wind + wind_diurnal) + rng.uniform(-0.85, 0.85)))

            # Solar geometry GHI / DNI (W/m^2)
            solar_elev = max(0.0, math.sin((h - 5.8) * math.pi / 12.6))
            clear_sky_ghi = 980.0 * (solar_elev ** 1.18)
            ghi = max(0.0, clear_sky_ghi * (1.0 - 0.74 * (cloud_state ** 1.35)))
            dni = max(0.0, ghi * max(0.12, 1.0 - 0.88 * cloud_state))

            # Diurnal ambient temperature (°C)
            amb_temp = base_temp + temp_amp * math.sin((h - 9.0) / 24.0 * 2.0 * math.pi) + rng.uniform(-0.4, 0.4)

            # 1. PV physics with cell heating derating
            t_cell = amb_temp + 0.028 * ghi
            temp_derate = max(0.80, 1.0 - 0.0042 * (t_cell - 25.0))
            pv_kw = round(max(0.0, 5000.0 * (ghi / 1000.0) * temp_derate * 0.975), 2)

            # 2. Wind physics via piecewise cubic curve
            wind_kw = round(_wind_power_kw(wind_state, 3000.0), 2)

            # 3. Sub-sector loads (Manufacturing + AIDC + HVAC + Water Aux)
            wk_scale = 0.78 if is_weekend else 1.0
            shift_bump = 1180.0 if (8 <= h <= 19) else (360.0 if (6 <= h <= 21) else 0.0)
            mfg_load = (1450.0 + shift_bump + 180.0 * math.sin((h - 7) / 24.0 * 2.0 * math.pi)) * wk_scale + rng.uniform(-85, 85)
            mfg_load = max(650.0, mfg_load)

            # AIDC compute load (base inference + training bursts)
            aidc_load = 760.0 + (180.0 if (9 <= h <= 22) else 60.0) + rng.uniform(-35, 35)

            # HVAC cooling load coupled nonlinearly to ambient temperature above 22°C
            cdd = max(0.0, amb_temp - 22.0)
            hvac_load = 180.0 + (48.0 * cdd + 1.8 * (cdd ** 1.65)) * (1.0 if 8 <= h <= 21 else 0.55) + rng.uniform(-25, 25)
            if day_str == "2026-09-18" and 14 <= h <= 20:
                hvac_load += 420.0  # heatwave peak stress

            water_aux = 165.0 + 55.0 * (1.0 if 8 <= h <= 20 else 0.3) + rng.uniform(-10, 10)
            load_kw = round(mfg_load + aidc_load + hvac_load + water_aux, 2)

            # 4. Gas, Water, Water Quality & Biogas
            gas_m3 = round(max(30.0, 78.0 + 24.0 * (1.0 if 8 <= h <= 20 else 0.0) * wk_scale + rng.uniform(-4.5, 4.5)), 2)
            water_m3 = round(max(55.0, 92.0 + 40.0 * (1.0 if 8 <= h <= 20 else 0.0) * wk_scale + rng.uniform(-7.0, 7.0)), 2)
            reuse_ratio = min(0.84, max(0.56, 0.68 + 0.05 * math.sin(h / 24.0 * 2 * math.pi) + rng.uniform(-0.04, 0.04)))
            reused_water_m3 = round(min(water_m3 * 0.92, water_m3 * reuse_ratio), 2)

            load_factor = mfg_load / 2000.0
            cod_spike = 68.0 if (day_str == "2026-09-22" and 13 <= h <= 16) else 0.0  # reproducible anomaly event
            cod = round(168.0 + 55.0 * load_factor + 14.0 * math.sin((h - 7) / 24.0 * 2 * math.pi) + cod_spike + rng.uniform(-5, 5), 1)
            nh3 = round(13.8 + 5.6 * load_factor + (5.2 if cod_spike else 0.0) + rng.uniform(-0.8, 0.8), 2)
            no3 = round(2.0 + 0.9 * load_factor + rng.uniform(-0.2, 0.2), 2)
            biogas_m3 = round(water_m3 * (cod / 1000.0) * 0.85 * 0.35, 2)

            # 5. Dual-track electricity spot market (DA/RT LMP) & dynamic grid carbon factor
            tou = _tou_price(h)
            net_kw = load_kw - pv_kw - wind_kw
            ren_share = (pv_kw + wind_kw) / max(1.0, load_kw)

            # Endogenous negative LMP when renewable oversupply occurs around midday
            if ren_share > 1.12 and 10 <= h <= 15:
                da_lmp = round(max(-0.18, 0.14 - 0.26 * (ren_share - 0.95) + rng.uniform(-0.02, 0.02)), 3)
            elif net_kw > 3600.0:
                da_lmp = round(tou * (1.22 + 0.00018 * (net_kw - 3600.0)) + rng.uniform(-0.04, 0.04), 3)
            else:
                da_lmp = round(tou * (0.94 - 0.18 * min(1.0, ren_share)) + rng.uniform(-0.03, 0.03), 3)

            if day_str == "2026-09-26" and 11 <= h <= 14:
                da_lmp = round(-0.15 + 0.025 * abs(h - 12.5), 3)

            rt_lmp = round(da_lmp + rng.gauss(0.0, 0.065), 3)
            # Dynamic marginal grid carbon intensity (lower when solar is abundant on regional grid)
            grid_ef = round(max(0.24, min(0.76, 0.66 - 0.24 * solar_elev * (1.0 - 0.45 * cloud_state) - 0.06 * min(1.0, wind_state / 12.0))), 3)
            carbon_price = round(92.0 + 0.14 * day_idx + 4.0 * math.sin(day_idx / 12.0), 2)

            weather_rows.append((
                ts_iso, day_str, h, dow, is_weekend, regime,
                round(ghi, 1), round(dni, 1), round(cloud_state, 3), round(amb_temp, 2), round(wind_state, 2),
            ))
            telemetry_rows.append((
                ts_iso, day_str, pv_kw, wind_kw, load_kw,
                round(mfg_load, 2), round(aidc_load, 2), round(hvac_load, 2), round(water_aux, 2),
                gas_m3, water_m3, reused_water_m3, cod, nh3, no3, biogas_m3,
            ))
            market_rows.append((
                ts_iso, day_str, tou, da_lmp, rt_lmp, grid_ef, carbon_price,
            ))

            if day_str >= export_cutoff:
                export_records.append({
                    "timestamp": ts_iso,
                    "load_kw": load_kw,
                    "pv_kw": pv_kw,
                    "wind_kw": wind_kw,
                    "price_cny_kwh": tou,
                    "gas_m3": gas_m3,
                    "water_m3": water_m3,
                    "reused_water_m3": reused_water_m3,
                    # Extended physical metadata (ignored safely by strict legacy checks, used by enhanced UI)
                    "weather_regime": regime,
                    "ghi_w_m2": round(ghi, 1),
                    "ambient_temp_c": round(amb_temp, 2),
                    "wind_speed_ms": round(wind_state, 2),
                    "da_lmp_cny": da_lmp,
                    "rt_lmp_cny": rt_lmp,
                    "grid_ef_kg_kwh": grid_ef,
                })

    # Write into unified SQLite WAL database
    target_db = db_path or park_db.DB_PATH
    park_db.init_schema(target_db)
    with park_db.connect(target_db) as conn:
        conn.execute("DELETE FROM market_carbon_hourly")
        conn.execute("DELETE FROM park_telemetry_hourly")
        conn.execute("DELETE FROM weather_hourly")
        conn.execute("DELETE FROM park_assets")
        conn.execute("DELETE FROM scenario_days")

        conn.executemany(
            "INSERT INTO weather_hourly VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            weather_rows,
        )
        conn.executemany(
            "INSERT INTO park_telemetry_hourly VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            telemetry_rows,
        )
        conn.executemany(
            "INSERT INTO market_carbon_hourly VALUES (?, ?, ?, ?, ?, ?, ?)",
            market_rows,
        )
        conn.executemany(
            "INSERT INTO park_assets VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(a["id"], a["name"], a["type"], a["capacity"], a["zone"], a["rated_kw"], json.dumps(a["meta"], ensure_ascii=False)) for a in ASSETS],
        )
        conn.executemany(
            "INSERT INTO scenario_days VALUES (?, ?, ?, ?, ?, ?, ?)",
            [
                (meta["code"], day, meta["label"], meta["icon"], meta["regime"], meta["description"], meta["highlight_metric"])
                for day, meta in PINNED_SCENARIOS.items()
            ],
        )

    # Export backward-compatible 30-day (720h) operations.json synced with DB
    ops_path = ROOT / "data" / "operations.json"
    if write_operations_json:
        payload = {
            "schema_version": 2,
            "is_simulated": True,
            "seed": seed,
            "park_name": "青屿 · 零碳示范园区",
            "timezone": "Asia/Shanghai",
            "interval_hours": 1,
            "db_source": "data/qingyu_park.db",
            "assumptions": ASSUMPTIONS,
            "assets": [{k: v for k, v in a.items() if k in ("id", "name", "type", "capacity", "zone")} for a in ASSETS],
            "records": export_records,
        }
        ops_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "db_path": str(target_db),
        "total_hours": len(telemetry_rows),
        "total_days": total_days,
        "exported_hours": len(export_records),
        "operations_json": str(ops_path) if write_operations_json else None,
    }


if __name__ == "__main__":
    info = build_database()
    print(f"Built unified DB ({info['total_days']}d / {info['total_hours']}h) -> {info['db_path']}")
    print(f"Synced 30d ({info['exported_hours']}h) -> {info['operations_json']}")

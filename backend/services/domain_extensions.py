"""Domain-authoritative Zero-Carbon Park compliance, 24/7 CFE, BMS health & AIDC Compute-Power Synergy.

Formulas strictly aligned with:
- NDRC [2025] No. 910 National Zero-Carbon Park Indicator System (Equivalent vs Calorific Coal Conversion)
- 24/7 Carbon-Free Energy (CFE) hourly matching
- AIDC Compute-Power Synergy (DVFS P_dyn ~ V^2*f, Checkpoint time-shifting, Liquid-cooling heat recovery)
- BESS BMS thermal & Equivalent Full Cycles (EFC) health monitoring
"""
from __future__ import annotations

# Standard coal conversion factors
EQUIVALENT_KGCE_KWH = 0.3000   # 等价值：3.00 tce / 万 kWh (国家级零碳园区标准口径)
CALORIFIC_KGCE_KWH = 0.1229    # 当量值：1.229 tce / 万 kWh (常见误算陷阱对照)
GAS_KGCE_M3 = 1.2143           # 天然气折标煤系数：12.143 tce / 万 m³


def evaluate_national_zero_carbon(plan: list[dict], assumptions: dict) -> dict:
    """Compute official National Zero-Carbon Park KPIs + Equivalent vs Calorific trap contrast + 24/7 CFE."""
    total_load_kwh = sum(r["load_kw"] for r in plan)
    total_pv_kwh = sum(r["pv_kw"] for r in plan)
    total_wind_kwh = sum(r["wind_kw"] for r in plan)
    total_grid_imp_kwh = sum(r["grid_import_kw"] for r in plan)
    total_gas_m3 = sum(r["gas_m3"] for r in plan)
    total_water = sum(r["water_m3"] for r in plan)
    total_reused = sum(r["reused_water_m3"] for r in plan)
    scope1_t = sum(r["scope1_kg"] for r in plan) / 1000.0
    scope2_t = sum(r["scope2_kg"] for r in plan) / 1000.0
    total_carbon_t = scope1_t + scope2_t

    # 24/7 CFE Hourly Matching: CFE% = sum(min(L_h, G_h^CFE + S_h^dis)) / sum(L_h)
    hourly_cfe = []
    matched_kwh = 0.0
    for r in plan:
        load_h = max(0.0, r["load_kw"])
        # Direct green generation + battery discharge (bounded by load)
        clean_supply = max(0.0, r["pv_kw"] + r["wind_kw"] + r["discharge_kw"] - r["charge_kw"])
        matched = min(load_h, clean_supply)
        matched_kwh += matched
        ratio = (matched / load_h * 100.0) if load_h > 0 else 100.0
        hourly_cfe.append({
            "hour": r["timestamp"][11:16],
            "cfe_pct": round(ratio, 1),
            "load_kw": round(load_h, 1),
            "clean_kw": round(clean_supply, 1),
            "grid_import_kw": round(r["grid_import_kw"], 1),
        })
    cfe_24_7_pct = (matched_kwh / total_load_kwh * 100.0) if total_load_kwh > 0 else 0.0

    # Equivalent coal consumption (等价值口径 - 国家考核标准)
    elec_eq_tce = total_load_kwh * EQUIVALENT_KGCE_KWH / 1000.0
    gas_tce = total_gas_m3 * GAS_KGCE_M3 / 1000.0
    total_eq_tce = elec_eq_tce + gas_tce
    carbon_per_tce_eq = (total_carbon_t / total_eq_tce) if total_eq_tce > 0 else 0.0

    # Calorific coal consumption (当量值口径 - 错误陷阱对照)
    elec_cal_tce = total_load_kwh * CALORIFIC_KGCE_KWH / 1000.0
    total_cal_tce = elec_cal_tce + gas_tce
    carbon_per_tce_cal = (total_carbon_t / total_cal_tce) if total_cal_tce > 0 else 0.0

    # Clean energy consumption share (等价值)
    clean_elec_kwh = min(total_load_kwh, max(0.0, total_load_kwh - total_grid_imp_kwh))
    clean_eq_tce = clean_elec_kwh * EQUIVALENT_KGCE_KWH / 1000.0
    clean_energy_share_pct = (clean_eq_tce / total_eq_tce * 100.0) if total_eq_tce > 0 else 0.0

    water_reuse_pct = (total_reused / total_water * 100.0) if total_water > 0 else 0.0

    # Thresholds per NDRC [2025] No. 910 (medium-scale 20-100万tce: <= 0.20 tCO2/tce)
    threshold_core = 0.20
    return {
        "standard": "发改环资〔2025〕910号《国家级零碳园区建设指标体系（试行）》",
        "core_indicator": {
            "name": "单位能耗碳排放（等价值）",
            "value_tco2_tce": round(carbon_per_tce_eq, 4),
            "threshold_tco2_tce": threshold_core,
            "passed": carbon_per_tce_eq <= threshold_core,
            "calorific_trap_value_tco2_tce": round(carbon_per_tce_cal, 4),
            "trap_distortion_pct": round((carbon_per_tce_cal / carbon_per_tce_eq - 1.0) * 100.0, 1) if carbon_per_tce_eq > 0 else 0.0,
        },
        "energy_tce": {
            "equivalent_tce": round(total_eq_tce, 2),
            "calorific_tce": round(total_cal_tce, 2),
            "elec_eq_factor": EQUIVALENT_KGCE_KWH,
            "elec_cal_factor": CALORIFIC_KGCE_KWH,
        },
        "guiding_indicators": [
            {"name": "清洁能源消费占比（等价值）", "value": round(clean_energy_share_pct, 1), "target": 90.0, "unit": "%", "passed": clean_energy_share_pct >= 90.0},
            {"name": "24/7 小时级绿电匹配度 (CFE)", "value": round(cfe_24_7_pct, 1), "target": 85.0, "unit": "%", "passed": cfe_24_7_pct >= 85.0},
            {"name": "工业中水重复利用率", "value": round(water_reuse_pct, 1), "target": 80.0, "unit": "%", "passed": water_reuse_pct >= 80.0},
        ],
        "cfe_24_7_pct": round(cfe_24_7_pct, 1),
        "hourly_cfe": hourly_cfe,
        "boundary_note": "核心指标采用电力等价值(0.3000 kgce/kWh)折标煤，严禁使用CCER抵扣替代达标；24/7 CFE按小时同步匹配口径统计。",
    }


def evaluate_bms_health(plan: list[dict], assumptions: dict) -> dict:
    """Compute BESS BMS telemetry: Equivalent Full Cycles (EFC), peak C-rate, thermal rise & SOH impact."""
    cap = float(assumptions.get("battery_capacity_kwh") or 0.0)
    if cap <= 0 or not plan:
        return {"efc_daily": 0.0, "peak_c_rate": 0.0, "est_peak_temp_c": 25.0, "daily_soh_fade_pct": 0.0, "status": "无储能配置"}
    throughput = sum(r["charge_kw"] + r["discharge_kw"] for r in plan)
    efc = throughput / (2.0 * cap)
    peak_p = max(max(r["charge_kw"], r["discharge_kw"]) for r in plan)
    c_rate = peak_p / cap
    # Simplified lumped thermal rise: ambient 25°C + ohmic heating proportional to C-rate^2
    peak_temp = 25.0 + 18.0 * (c_rate ** 2) + 4.5 * c_rate
    # Typical LFP 6000 cycles to 80% SOH -> 0.00333% SOH fade per EFC, weighted by thermal factor
    thermal_factor = 1.0 + max(0.0, (peak_temp - 35.0) * 0.04)
    soh_fade = efc * (20.0 / 6000.0) * thermal_factor
    status = "热安全优良" if peak_temp < 38.0 else ("温升注意" if peak_temp < 45.0 else "高温预警")
    return {
        "efc_daily": round(efc, 3),
        "peak_c_rate": round(c_rate, 3),
        "est_peak_temp_c": round(peak_temp, 1),
        "daily_soh_fade_pct": round(soh_fade, 5),
        "est_calendar_years": round(20.0 / max(1e-6, soh_fade * 365.0), 1) if soh_fade > 0 else 15.0,
        "status": status,
    }


def evaluate_aidc_compute_synergy(
    plan: list[dict],
    assumptions: dict,
    it_load_kw: float = 800.0,
    trainable_pct: float = 40.0,
    dvfs_cap_pct: float = 15.0,
    pue: float = 1.20,
    liquid_heat_recovery: bool = True,
) -> dict:
    """Model AIDC Compute-Power Synergy: Checkpoint time-shifting + GPU DVFS power capping + liquid-cooling heat recovery.

    Based on P_dyn ~ C * V^2 * f: a 15% frequency cap cuts dynamic power ~30-35% with <10% throughput drop on memory-bound workloads.
    """
    n = len(plan)
    if n == 0:
        return {"saving_cny": 0.0, "carbon_saving_kg": 0.0}

    grid_ef = float(assumptions.get("grid_kgco2_kwh", 0.58))
    gas_ef = float(assumptions.get("gas_kgco2_m3", 2.16))
    gas_price_cny_m3 = 3.2  # reference industrial gas tariff for heat-recovery substitution

    # 1. GPU DVFS Power Capping during peak tariff hours (price >= 0.95 CNY/kWh)
    # Power reduction factor from CMOS scaling: 1 - (1 - df)^2.2 (capped conservatively)
    freq_drop = max(0.0, min(0.25, dvfs_cap_pct / 100.0))
    dvfs_power_cut_ratio = min(0.40, 1.0 - (1.0 - freq_drop) ** 2.2)
    throughput_loss_pct = round(freq_drop * 0.55 * 100.0, 1)  # memory-bound elasticity

    peak_hours = [r for r in plan if r["price_cny_kwh"] >= 0.95]
    valley_hours = sorted(plan, key=lambda r: (r["price_cny_kwh"], r["grid_import_kw"]))[: max(1, len(peak_hours))]
    avg_peak_price = sum(r["price_cny_kwh"] for r in peak_hours) / max(1, len(peak_hours))
    avg_valley_price = sum(r["price_cny_kwh"] for r in valley_hours) / max(1, len(valley_hours))

    # 2. Offline Training Checkpoint Time-Shifting: shift trainable share out of peak into valley/surplus hours
    trainable_kw = it_load_kw * (max(0.0, min(80.0, trainable_pct)) / 100.0)
    shifted_kwh = trainable_kw * pue * len(peak_hours)
    # Account for 4% checkpoint save/restore overhead
    net_shift_saving_cny = shifted_kwh * max(0.0, avg_peak_price - avg_valley_price) * 0.96
    # Estimate surplus green absorption when shifted to valley/high-PV hours
    surplus_avail_kwh = sum(r["grid_export_kw"] for r in plan)
    green_shifted_kwh = min(shifted_kwh, surplus_avail_kwh)
    shift_carbon_saving_kg = green_shifted_kwh * grid_ef

    # 3. DVFS on remaining non-shifted peak IT load
    remaining_peak_kw = max(0.0, it_load_kw - trainable_kw)
    dvfs_shed_kw = remaining_peak_kw * dvfs_power_cut_ratio * pue
    dvfs_energy_saved_kwh = dvfs_shed_kw * len(peak_hours)
    dvfs_saving_cny = dvfs_energy_saved_kwh * avg_peak_price
    dvfs_carbon_saving_kg = dvfs_energy_saved_kwh * grid_ef

    # 4. Liquid-Cooling Waste Heat Recovery -> substitutes industrial gas boiler (90% thermal eff)
    heat_recovered_kwh = (it_load_kw * 24.0 * 0.68) if liquid_heat_recovery else 0.0
    # 1 m3 natural gas ~ 9.8 kWh_th * 0.90 boiler eff = 8.82 kWh_th
    gas_displaced_m3 = heat_recovered_kwh / 8.82
    heat_saving_cny = gas_displaced_m3 * gas_price_cny_m3
    heat_carbon_saving_kg = gas_displaced_m3 * gas_ef

    total_saving_cny = net_shift_saving_cny + dvfs_saving_cny + heat_saving_cny
    total_carbon_saving_kg = shift_carbon_saving_kg + dvfs_carbon_saving_kg + heat_carbon_saving_kg
    peak_shaving_kw = trainable_kw * pue + dvfs_shed_kw

    return {
        "it_load_kw": it_load_kw,
        "pue": pue,
        "peak_hours_count": len(peak_hours),
        "checkpoint_shift": {
            "shifted_kwh": round(shifted_kwh, 1),
            "green_surplus_absorbed_kwh": round(green_shifted_kwh, 1),
            "saving_cny": round(net_shift_saving_cny, 2),
        },
        "gpu_dvfs": {
            "freq_cap_pct": dvfs_cap_pct,
            "power_cut_pct": round(dvfs_power_cut_ratio * 100.0, 1),
            "est_throughput_impact_pct": throughput_loss_pct,
            "shed_kw": round(dvfs_shed_kw, 1),
            "saving_cny": round(dvfs_saving_cny, 2),
        },
        "liquid_heat_recovery": {
            "enabled": liquid_heat_recovery,
            "recovered_kwh_th": round(heat_recovered_kwh, 1),
            "gas_displaced_m3": round(gas_displaced_m3, 1),
            "saving_cny": round(heat_saving_cny, 2),
            "carbon_saving_kg": round(heat_carbon_saving_kg, 1),
        },
        "peak_shaving_kw": round(peak_shaving_kw, 1),
        "total_saving_cny": round(total_saving_cny, 2),
        "total_carbon_saving_kg": round(total_carbon_saving_kg, 1),
        "boundary": "独立算电协同仿真情景：离线训练采用Checkpoint时间平移(计4%保存开销)，在线负载采用GPU DVFS温和降频(受SLA约束)，液冷余热按68%可回收率替代燃气锅炉；需结合实际算力租赁机会成本与SLA复核。",
    }

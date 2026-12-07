"""Direct Green Power (650/1192 Policy Redlines), Battery Green-Attribute Dilution, and EU CBAM Ledger."""
from __future__ import annotations

from typing import Any

from backend.services import operations as op
from backend.services import park_db


def evaluate_direct_green_and_cbam(
    day: str | None = None,
    days: int = 7,
    strategy: str = "optimal",
    reserved_grid_mw: float = 3.2,
    internal_lcoe_cny: float = 0.24,
    eu_ets_eur_t: float = 78.0,
    cn_ets_cny_t: float = 98.0,
    eur_cny_rate: float = 7.85,
) -> dict[str, Any]:
    """Evaluate 650/1192 direct green compliance redlines, tariff ledger, battery dilution & CBAM savings."""
    all_days = park_db.list_days()
    end_day = day or all_days[-1]
    if end_day not in all_days:
        raise ValueError(f"日期 {end_day} 不存在")

    joined = park_db.fetch_joined_hourly(end_day=end_day, limit_days=max(1, min(30, int(days))))
    if not joined:
        raise ValueError("所选窗口无小时级数据")

    source = op.read_source()
    assumptions = source["assumptions"]

    # Map joined DB records into operations dispatch schema
    rows = [
        {
            "timestamp": r["timestamp"],
            "load_kw": r["load_kw"],
            "pv_kw": r["pv_kw"],
            "wind_kw": r["wind_kw"],
            "price_cny_kwh": r["tou_price_cny"],
            "gas_m3": r["gas_m3"],
            "water_m3": r["water_m3"],
            "reused_water_m3": r["reused_water_m3"],
            "grid_ef_kg_kwh": r["grid_ef_kg_kwh"],
        }
        for r in joined
    ]
    plan = op.dispatch(rows, assumptions, strategy)

    # 1. Hourly battery green-attribute dilution physics
    cap = float(assumptions["battery_capacity_kwh"])
    ce = float(assumptions["charge_efficiency"])
    de = float(assumptions["discharge_efficiency"])
    e_total = cap * float(assumptions["soc_initial"])
    e_green = e_total * 0.65  # initial battery energy green share assumption

    dilution_series = []
    total_pv_wind = 0.0
    total_load = 0.0
    total_export = 0.0
    total_import = 0.0
    physically_green_load = 0.0
    mixed_charge_kwh = 0.0

    for idx, r in enumerate(plan):
        ren = float(r["pv_kw"]) + float(r["wind_kw"])
        load = float(r["load_kw"])
        ch = float(r["charge_kw"])
        dis = float(r["discharge_kw"])
        imp = float(r["grid_import_kw"])
        exp = float(r["grid_export_kw"])

        total_pv_wind += ren
        total_load += load
        total_export += exp
        total_import += imp

        # Direct green supply to load first; surplus green goes to battery before grid
        direct_green_to_load = min(load, ren)
        surplus_green = max(0.0, ren - direct_green_to_load)
        green_ch = min(ch, surplus_green)
        grid_ch = max(0.0, ch - green_ch)
        if grid_ch > 1.0:
            mixed_charge_kwh += grid_ch

        green_ratio_before = (e_green / e_total) if e_total > 1e-6 else 0.0
        dis_energy_removed = dis / de
        green_dis_out = dis * green_ratio_before

        # Update green vs total stored energy
        e_green = max(0.0, e_green + green_ch * ce - dis_energy_removed * green_ratio_before)
        e_total = max(1e-6, e_total + ch * ce - dis_energy_removed)
        e_green = min(e_total, e_green)
        green_ratio_after = e_green / e_total

        hour_green_load = min(load, direct_green_to_load + green_dis_out)
        physically_green_load += hour_green_load

        if idx >= len(plan) - 24:  # last 24h detail series
            dilution_series.append({
                "hour": r["timestamp"][11:16],
                "direct_green_kw": round(direct_green_to_load, 1),
                "battery_green_dis_kw": round(green_dis_out, 1),
                "battery_brown_dis_kw": round(max(0.0, dis - green_dis_out), 1),
                "grid_import_kw": round(imp, 1),
                "battery_green_purity_pct": round(green_ratio_after * 100.0, 1),
            })

    # 2. National 650/1192 Direct Green Power 3 Policy Redlines
    self_use_pct = ((total_pv_wind - total_export) / total_pv_wind * 100.0) if total_pv_wind > 0 else 0.0
    export_ratio_pct = (total_export / total_pv_wind * 100.0) if total_pv_wind > 0 else 0.0
    green_load_share_pct = (physically_green_load / total_load * 100.0) if total_load > 0 else 0.0

    redlines = [
        {
            "id": "self_use",
            "name": "新能源自发自用占比",
            "value_pct": round(self_use_pct, 1),
            "threshold_pct": 60.0,
            "operator": ">=",
            "passed": self_use_pct >= 60.0,
            "policy_ref": "发改能源〔2025〕650号文",
        },
        {
            "id": "anti_backflow",
            "name": "反送公网电量占比",
            "value_pct": round(export_ratio_pct, 1),
            "threshold_pct": 20.0,
            "operator": "<=",
            "passed": export_ratio_pct <= 20.0,
            "policy_ref": "发改能源〔2025〕650号文防逆流上限",
        },
        {
            "id": "green_load_share",
            "name": "总用电物理绿电占比",
            "value_pct": round(green_load_share_pct, 1),
            "threshold_pct": 35.0,
            "operator": ">=",
            "passed": green_load_share_pct >= 35.0,
            "policy_ref": "2030 绿电直连 ≥35% 标杆",
        },
    ]

    # 3. 1192-Doc Annualized Tariff & Grid Capacity Ledger (scaled to 365 days)
    scale_year = 365.0 / max(1.0, len(plan) / 24.0)
    annual_load_mwh = total_load * scale_year / 1000.0
    annual_green_mwh = physically_green_load * scale_year / 1000.0
    annual_imp_mwh = total_import * scale_year / 1000.0
    annual_exp_mwh = total_export * scale_year / 1000.0

    # Option A: Traditional public grid (full 5.0 MW demand charge + catalog electricity)
    trad_energy_wan = annual_load_mwh * 0.72 / 10.0  # 万元
    trad_capacity_wan = 5.0 * 1000.0 * 42.0 * 12.0 / 10000.0  # 42 CNY/kW·month
    trad_total_wan = trad_energy_wan + trad_capacity_wan

    # Option B: Direct Green (full 5.0 MW reserved grid capacity — shows 1192 capacity trap)
    dg_full_internal_wan = annual_green_mwh * internal_lcoe_cny / 10.0
    dg_full_grid_wan = annual_imp_mwh * 0.76 / 10.0
    dg_full_cap_wan = 5.0 * 1000.0 * 42.0 * 12.0 / 10000.0
    dg_full_sys_wan = annual_green_mwh * 0.045 / 10.0  # system operation + policy cross-subsidy
    dg_full_rev_wan = annual_exp_mwh * 0.25 / 10.0
    dg_full_total_wan = dg_full_internal_wan + dg_full_grid_wan + dg_full_cap_wan + dg_full_sys_wan - dg_full_rev_wan

    # Option C: Direct Green + Storage/Flex Capacity Compression (reserved_grid_mw)
    dg_opt_cap_wan = float(reserved_grid_mw) * 1000.0 * 42.0 * 12.0 / 10000.0
    dg_opt_total_wan = dg_full_internal_wan + dg_full_grid_wan + dg_opt_cap_wan + dg_full_sys_wan - dg_full_rev_wan

    tariff_ledger = {
        "annual_load_mwh": round(annual_load_mwh, 1),
        "annual_green_mwh": round(annual_green_mwh, 1),
        "reserved_grid_mw": reserved_grid_mw,
        "options": [
            {
                "name": "传统公网全购电",
                "energy_cost_wan": round(trad_energy_wan, 1),
                "capacity_fee_wan": round(trad_capacity_wan, 1),
                "system_fee_wan": 0.0,
                "total_wan": round(trad_total_wan, 1),
                "avg_cny_kwh": round(trad_total_wan * 10.0 / max(1.0, annual_load_mwh), 3),
            },
            {
                "name": "绿电直连（满额 5MW 接网）",
                "energy_cost_wan": round(dg_full_internal_wan + dg_full_grid_wan - dg_full_rev_wan, 1),
                "capacity_fee_wan": round(dg_full_cap_wan, 1),
                "system_fee_wan": round(dg_full_sys_wan, 1),
                "total_wan": round(dg_full_total_wan, 1),
                "avg_cny_kwh": round(dg_full_total_wan * 10.0 / max(1.0, annual_load_mwh), 3),
            },
            {
                "name": f"绿电直连 + 压减接网 ({reserved_grid_mw:.1f}MW)",
                "energy_cost_wan": round(dg_full_internal_wan + dg_full_grid_wan - dg_full_rev_wan, 1),
                "capacity_fee_wan": round(dg_opt_cap_wan, 1),
                "system_fee_wan": round(dg_full_sys_wan, 1),
                "total_wan": round(dg_opt_total_wan, 1),
                "avg_cny_kwh": round(dg_opt_total_wan * 10.0 / max(1.0, annual_load_mwh), 3),
            },
        ],
        "annual_saving_wan": round(trad_total_wan - dg_opt_total_wan, 1),
    }

    # 4. EU CBAM Export Product Carbon Tariff Ledger
    cn_ets_eur = cn_ets_cny_t / max(0.1, eur_cny_rate)
    net_cbam_eur_t = max(0.0, eu_ets_eur_t - cn_ets_eur)
    green_frac = min(1.0, green_load_share_pct / 100.0)
    products_spec = [
        {"cn_code": "7601", "name": "低碳再生铝锭", "annual_tons": 4500, "direct_t_t": 0.48, "elec_kwh_t": 13500},
        {"cn_code": "7208", "name": "电炉短流程特种钢", "annual_tons": 8200, "direct_t_t": 0.35, "elec_kwh_t": 680},
        {"cn_code": "8504", "name": "新能源精密功率模组", "annual_tons": 3100, "direct_t_t": 0.16, "elec_kwh_t": 2200},
    ]
    cbam_products = []
    total_cbam_saving_wan = 0.0
    for p in products_spec:
        base_ind = p["elec_kwh_t"] * 0.58 / 1000.0
        dg_ind = base_ind * (1.0 - green_frac)
        base_intensity = p["direct_t_t"] + base_ind
        dg_intensity = p["direct_t_t"] + dg_ind
        base_tax_eur_t = base_intensity * net_cbam_eur_t
        dg_tax_eur_t = dg_intensity * net_cbam_eur_t
        saving_wan = (base_tax_eur_t - dg_tax_eur_t) * p["annual_tons"] * eur_cny_rate / 10000.0
        total_cbam_saving_wan += saving_wan
        cbam_products.append({
            "cn_code": p["cn_code"],
            "name": p["name"],
            "annual_tons": p["annual_tons"],
            "base_intensity_t_t": round(base_intensity, 3),
            "direct_green_intensity_t_t": round(dg_intensity, 3),
            "base_cbam_eur_t": round(base_tax_eur_t, 1),
            "direct_green_cbam_eur_t": round(dg_tax_eur_t, 1),
            "annual_saving_wan": round(saving_wan, 1),
        })

    return {
        "day": end_day,
        "window_days": max(1, min(30, int(days))),
        "all_redlines_passed": all(r["passed"] for r in redlines),
        "redlines": redlines,
        "dilution": {
            "mixed_grid_charge_kwh": round(mixed_charge_kwh, 1),
            "end_battery_green_purity_pct": dilution_series[-1]["battery_green_purity_pct"] if dilution_series else 65.0,
            "series": dilution_series,
        },
        "tariff_ledger": tariff_ledger,
        "cbam": {
            "eu_ets_eur_t": eu_ets_eur_t,
            "cn_ets_cny_t": cn_ets_cny_t,
            "net_spread_eur_t": round(net_cbam_eur_t, 1),
            "total_annual_saving_wan": round(total_cbam_saving_wan, 1),
            "products": cbam_products,
        },
        "policy_note": "严格区分物理直连绿电与公网谷段混充电量；CBAM 税负按 EU ETS 扣除中国碳价后的净价差逐工序测算。",
    }

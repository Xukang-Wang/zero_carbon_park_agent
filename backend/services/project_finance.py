"""Energy Project Finance & Bankability Engine (SPV, WACC, 15-Year Cash Flow Waterfall, P50/P90 DSCR, IRR Heatmap)."""
from __future__ import annotations

from typing import Any


def _compute_irr(cashflows: list[float]) -> float:
    """Robust bisection IRR solver (returns percentage, e.g. 9.4)."""
    def npv(r: float) -> float:
        return sum(cf / ((1.0 + r) ** t) for t, cf in enumerate(cashflows))

    lo, hi = -0.35, 0.80
    if npv(lo) * npv(hi) > 0:
        return 0.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if npv(mid) > 0:
            lo = mid
        else:
            hi = mid
    return round(0.5 * (lo + hi) * 100.0, 2)


def evaluate_project_finance(
    pv_mw: float = 5.0,
    wind_mw: float = 3.0,
    bess_mwh: float = 5.0,
    capex_per_w_pv: float = 3.1,
    capex_per_w_wind: float = 4.6,
    capex_per_wh_bess: float = 0.88,
    debt_ratio_pct: float = 70.0,
    debt_rate_pct: float = 4.2,
    equity_cost_pct: float = 9.0,
    loan_years: int = 10,
    ppa_ratio_pct: float = 70.0,
    ppa_price_cny: float = 0.54,
    merchant_price_cny: float = 0.62,
    tax_rate_pct: float = 25.0,
) -> dict[str, Any]:
    """Compute SPV bankability: WACC, 15-yr waterfall, P50/P90 DSCR, LLCR, IRR, LCOE/LCOS, REITs valuation."""
    horizon = 15
    # Total CAPEX in 万元 (10,000 CNY)
    capex_pv_wan = pv_mw * 100.0 * capex_per_w_pv
    capex_wind_wan = wind_mw * 100.0 * capex_per_w_wind
    capex_bess_wan = bess_mwh * 100.0 * capex_per_wh_bess
    total_capex_wan = capex_pv_wan + capex_wind_wan + capex_bess_wan

    debt_ratio = max(0.0, min(0.85, debt_ratio_pct / 100.0))
    debt_wan = total_capex_wan * debt_ratio
    equity_wan = total_capex_wan - debt_wan
    r_d = debt_rate_pct / 100.0
    r_e = equity_cost_pct / 100.0
    tax = tax_rate_pct / 100.0

    # After-tax WACC
    wacc = (1.0 - debt_ratio) * r_e + debt_ratio * r_d * (1.0 - tax)

    # Equal-installment annuity debt service over loan_years
    if debt_wan > 0 and r_d > 0:
        annuity_factor = (r_d * ((1.0 + r_d) ** loan_years)) / (((1.0 + r_d) ** loan_years) - 1.0)
        annual_debt_service_wan = debt_wan * annuity_factor
    else:
        annual_debt_service_wan = debt_wan / max(1, loan_years)

    # Base P50 generation (MWh/yr): PV 1320 full-load hrs, Wind 2150 full-load hrs
    p50_pv_mwh = pv_mw * 1320.0
    p50_wind_mwh = wind_mw * 2150.0
    # BESS arbitrage + VPP ancillary boost (万元/年)
    bess_annual_cycles = 310.0
    bess_spread_cny = 0.56
    bess_rev_wan_yr1 = bess_mwh * bess_annual_cycles * 0.85 * bess_spread_cny / 10.0

    def _simulate(gen_factor: float, ppa_p: float, capex_mult: float = 1.0):
        cap_tot = total_capex_wan * capex_mult
        d_wan = cap_tot * debt_ratio
        e_wan = cap_tot - d_wan
        ds_wan = (d_wan * ((r_d * ((1.0 + r_d) ** loan_years)) / (((1.0 + r_d) ** loan_years) - 1.0))) if (d_wan > 0 and r_d > 0) else 0.0

        proj_cfs = [-cap_tot]
        eq_cfs = [-e_wan]
        dscr_list = []
        yearly = []
        pv_cfads_loan = 0.0
        total_gen_disc = 0.0
        total_cost_disc = cap_tot

        debt_bal = d_wan
        ppa_w = max(0.0, min(1.0, ppa_ratio_pct / 100.0))
        blended_price = ppa_w * ppa_p + (1.0 - ppa_w) * merchant_price_cny

        for yr in range(1, horizon + 1):
            deg_gen = (1.0 - 0.0055) ** (yr - 1)
            deg_bess = (1.0 - 0.018) ** (yr - 1)
            gen_mwh = (p50_pv_mwh + p50_wind_mwh) * gen_factor * deg_gen
            gen_rev = gen_mwh * blended_price / 10.0
            bess_rev = bess_rev_wan_yr1 * deg_bess * (0.95 if gen_factor < 1.0 else 1.0)
            # Green certificate / carbon benefit (~0.025 CNY/kWh)
            carbon_rev = gen_mwh * 0.025 / 10.0
            revenue = gen_rev + bess_rev + carbon_rev

            opex = (cap_tot * 0.018) * ((1.0 + 0.015) ** (yr - 1))
            ebitda = revenue - opex
            deprec = cap_tot / horizon
            interest = debt_bal * r_d if yr <= loan_years else 0.0
            ebt = ebitda - deprec - interest
            # Three-exemptions-three-halves green infrastructure tax holiday (yrs 1-3: 0%, yrs 4-6: 12.5%, yrs 7+: 25%)
            eff_tax = 0.0 if yr <= 3 else (tax * 0.5 if yr <= 6 else tax)
            tax_paid = max(0.0, ebt * eff_tax)
            cfads = ebitda - tax_paid

            ds = ds_wan if yr <= loan_years else 0.0
            principal = max(0.0, ds - interest)
            debt_bal = max(0.0, debt_bal - principal)

            dscr = (cfads / ds) if ds > 1e-6 else None
            if dscr is not None:
                dscr_list.append(dscr)
                pv_cfads_loan += cfads / ((1.0 + r_d) ** yr)

            eq_fcf = cfads - ds
            proj_cfs.append(cfads)
            eq_cfs.append(eq_fcf)

            disc = (1.0 + wacc) ** yr
            total_gen_disc += gen_mwh / disc
            total_cost_disc += opex / disc

            yearly.append({
                "year": f"Y{yr}",
                "revenue_wan": round(revenue, 1),
                "opex_wan": round(opex, 1),
                "ebitda_wan": round(ebitda, 1),
                "tax_wan": round(tax_paid, 1),
                "cfads_wan": round(cfads, 1),
                "debt_service_wan": round(ds, 1),
                "equity_fcf_wan": round(eq_fcf, 1),
                "dscr": round(dscr, 2) if dscr is not None else None,
            })

        npv_wan = sum(cf / ((1.0 + wacc) ** t) for t, cf in enumerate(proj_cfs))
        llcr = (pv_cfads_loan / d_wan) if d_wan > 1e-6 else 0.0
        lcoe = (total_cost_disc * 10.0) / max(1.0, total_gen_disc)
        return {
            "project_irr_pct": _compute_irr(proj_cfs),
            "equity_irr_pct": _compute_irr(eq_cfs),
            "npv_wan": round(npv_wan, 1),
            "min_dscr": round(min(dscr_list), 2) if dscr_list else 0.0,
            "avg_dscr": round(sum(dscr_list) / len(dscr_list), 2) if dscr_list else 0.0,
            "llcr": round(llcr, 2),
            "lcoe_cny_kwh": round(lcoe, 3),
            "yearly": yearly,
        }

    p50 = _simulate(1.00, ppa_price_cny)
    p90 = _simulate(0.88, ppa_price_cny)  # P90 low-resource stress year (-12% yield)

    # LCOS estimate (CNY/kWh discharged)
    lcos = round((capex_bess_wan * 10.0 / (bess_mwh * bess_annual_cycles * 12.0 * 0.85)) + 0.14, 3)

    # Green REITs / ABS exit valuation at Year 4 (cap rate = 6.2%)
    yr4_cfads = p50["yearly"][3]["cfads_wan"]
    reits_val_wan = round(yr4_cfads / 0.062, 1)

    # Year-1 Cash Flow Waterfall breakdown
    y1 = p50["yearly"][0]
    waterfall = [
        {"step": "年综合收入", "value_wan": y1["revenue_wan"], "kind": "pos"},
        {"step": "运维保险 OPEX", "value_wan": -y1["opex_wan"], "kind": "neg"},
        {"step": "EBITDA", "value_wan": y1["ebitda_wan"], "kind": "sub"},
        {"step": "所得税 (三免三减半)", "value_wan": -y1["tax_wan"], "kind": "neg"},
        {"step": "CFADS 偿债现金流", "value_wan": y1["cfads_wan"], "kind": "sub"},
        {"step": "银行还本付息", "value_wan": -y1["debt_service_wan"], "kind": "neg"},
        {"step": "股东自由现金流", "value_wan": y1["equity_fcf_wan"], "kind": "end"},
    ]

    # 5x5 Sensitivity Heatmap: PPA Price x CAPEX Multiplier -> Equity IRR
    ppa_grid = [round(ppa_price_cny + d, 2) for d in (-0.10, -0.05, 0.0, 0.05, 0.10)]
    capex_grid = [0.85, 0.92, 1.00, 1.08, 1.15]
    heatmap = []
    for ci, cm in enumerate(capex_grid):
        for pi, pp in enumerate(ppa_grid):
            sim = _simulate(1.00, pp, capex_mult=cm)
            heatmap.append({"x": pi, "y": ci, "ppa": pp, "capex_mult": cm, "equity_irr_pct": sim["equity_irr_pct"]})

    bankable = p90["min_dscr"] >= 1.20 and p50["min_dscr"] >= 1.30
    return {
        "capital_structure": {
            "total_capex_wan": round(total_capex_wan, 1),
            "pv_capex_wan": round(capex_pv_wan, 1),
            "wind_capex_wan": round(capex_wind_wan, 1),
            "bess_capex_wan": round(capex_bess_wan, 1),
            "debt_wan": round(debt_wan, 1),
            "equity_wan": round(equity_wan, 1),
            "wacc_pct": round(wacc * 100.0, 2),
            "annual_debt_service_wan": round(annual_debt_service_wan, 1),
        },
        "p50": p50,
        "p90": p90,
        "lcos_cny_kwh": lcos,
        "reits_exit_valuation_wan": reits_val_wan,
        "reits_moic": round(reits_val_wan / max(1.0, total_capex_wan), 2),
        "bankable": bankable,
        "bankability_verdict": "通过银行项目融资可融资性红线 (P90 Min DSCR ≥ 1.20x)" if bankable else "P90 偿债覆盖率不足 1.20x，建议降低杠杆率或提高 PPA 锁价比例",
        "waterfall_y1": waterfall,
        "sensitivity": {"ppa_axis": ppa_grid, "capex_axis": [f"{int(c*100)}%" for c in capex_grid], "cells": heatmap},
    }

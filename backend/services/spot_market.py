"""30-Day Dual-Track Electricity Spot Market (DA/RT LMP) Quantitative Backtest & CfD Risk Hedging Engine."""
from __future__ import annotations

import math
from typing import Any

from backend.services import operations as op
from backend.services import park_db


def run_spot_backtest(
    end_day: str | None = None,
    days: int = 30,
    cfd_ratio_pct: float = 60.0,
    cfd_strike_cny: float = 0.58,
    vpp_reserve_share_pct: float = 25.0,
) -> dict[str, Any]:
    """Backtest 30-day DA+RT spot trading + CfD hedging + non-double-counted VPP reserve co-clearing."""
    all_days = park_db.list_days()
    target_end = end_day or all_days[-1]
    if target_end not in all_days:
        raise ValueError(f"日期 {target_end} 不存在")

    joined = park_db.fetch_joined_hourly(end_day=target_end, limit_days=max(7, min(60, int(days))))
    source = op.read_source()
    a = source["assumptions"]

    # Split power cleanly between arbitrage and VPP reserve (zero double-counting!)
    vpp_frac = max(0.0, min(0.60, vpp_reserve_share_pct / 100.0))
    arb_power_kw = float(a["battery_power_kw"]) * (1.0 - vpp_frac)
    vpp_power_kw = float(a["battery_power_kw"]) * vpp_frac
    cfd_frac = max(0.0, min(0.95, cfd_ratio_pct / 100.0))

    # Group by day
    by_day: dict[str, list[dict]] = {}
    for r in joined:
        by_day.setdefault(r["day"], []).append(r)

    daily_records = []
    cum_merchant = 0.0
    cum_hedged = 0.0
    neg_hours_total = 0
    neg_capture_cny_total = 0.0
    imbalance_penalty_total = 0.0
    vpp_revenue_total = 0.0

    for d in sorted(by_day.keys()):
        d_rows = by_day[d]
        if len(d_rows) != 24:
            continue

        # Schedule BESS against DA LMP using reduced arbitrage power (no VPP double-counting)
        sub_a = {**a, "battery_power_kw": arb_power_kw}
        da_input = [
            {
                "timestamp": r["timestamp"],
                "load_kw": r["load_kw"],
                "pv_kw": r["pv_kw"],
                "wind_kw": r["wind_kw"],
                "price_cny_kwh": max(0.01, r["da_lmp_cny"]),
                "gas_m3": r["gas_m3"],
                "water_m3": r["water_m3"],
                "reused_water_m3": r["reused_water_m3"],
            }
            for r in d_rows
        ]
        plan = op.dispatch(da_input, sub_a, "optimal")

        merchant_pnl = 0.0
        hedged_pnl = 0.0
        day_neg_capture = 0.0
        day_imb_pen = 0.0

        for r, p in zip(d_rows, plan):
            da_p = float(r["da_lmp_cny"])
            rt_p = float(r["rt_lmp_cny"])
            ch = float(p["charge_kw"])
            dis = float(p["discharge_kw"])
            net_buy = float(p["grid_import_kw"])
            exp = float(p["grid_export_kw"])

            # Arbitrage & negative-price capture
            if da_p < 0 or rt_p < 0:
                neg_hours_total += 1
                eff_neg = min(da_p, rt_p)
                cap_gain = (-eff_neg) * (ch + min(400.0, exp) + 280.0)
                day_neg_capture += cap_gain
            else:
                cap_gain = 0.0

            # Arbitrage gross profit vs flat average tariff
            arb_gain = dis * da_p - ch * max(0.0, da_p) - (ch + dis) * float(a["degradation_cny_kwh"]) + cap_gain

            # RT deviation penalty (approx 6% forecast imbalance settled at |RT - DA| * 1.25)
            imb_kwh = 0.06 * abs(float(r["load_kw"]) - float(r["pv_kw"]))
            imb_pen = imb_kwh * abs(rt_p - da_p) * 1.25
            day_imb_pen += imb_pen

            # VPP ancillary capacity + mileage revenue on strictly dedicated vpp_power_kw
            vpp_hr_rev = vpp_power_kw * 0.065

            # Merchant net daily electricity value (arbitrage + VPP - imbalance - exposure volatility)
            # Express PnL as net trading gain relative to passive TOU benchmark
            tou_base = net_buy * float(r["tou_price_cny"])
            spot_cost = net_buy * da_p
            cfd_settlement = (net_buy * cfd_frac) * (da_p - cfd_strike_cny)  # positive = CfD pays park when LMP > strike

            hr_merch = (tou_base - spot_cost) + arb_gain + vpp_hr_rev - imb_pen
            hr_hedged = hr_merch + cfd_settlement
            merchant_pnl += hr_merch
            hedged_pnl += hr_hedged
            vpp_revenue_total += vpp_hr_rev

        cum_merchant += merchant_pnl
        cum_hedged += hedged_pnl
        neg_capture_cny_total += day_neg_capture
        imbalance_penalty_total += day_imb_pen

        daily_records.append({
            "day": d,
            "avg_da_lmp": round(sum(r["da_lmp_cny"] for r in d_rows) / 24.0, 3),
            "min_da_lmp": round(min(r["da_lmp_cny"] for r in d_rows), 3),
            "merchant_pnl_cny": round(merchant_pnl, 1),
            "hedged_pnl_cny": round(hedged_pnl, 1),
            "cum_merchant_cny": round(cum_merchant, 1),
            "cum_hedged_cny": round(cum_hedged, 1),
            "neg_capture_cny": round(day_neg_capture, 1),
        })

    def _risk_stats(vals: list[float]) -> dict[str, float]:
        if not vals:
            return {"mean": 0.0, "std": 0.0, "var95": 0.0, "cvar95": 0.0, "sharpe": 0.0}
        mu = sum(vals) / len(vals)
        std = math.sqrt(sum((x - mu) ** 2 for x in vals) / max(1, len(vals)))
        ordered = sorted(vals)
        k = max(1, int(math.ceil(0.05 * len(ordered))))
        var95 = ordered[k - 1]
        cvar95 = sum(ordered[:k]) / k
        sharpe = (mu / std * math.sqrt(252)) if std > 1e-6 else 0.0
        return {
            "mean": round(mu, 1),
            "std": round(std, 1),
            "var95": round(var95, 1),
            "cvar95": round(cvar95, 1),
            "sharpe": round(sharpe, 2),
        }

    merch_stats = _risk_stats([x["merchant_pnl_cny"] for x in daily_records])
    hedge_stats = _risk_stats([x["hedged_pnl_cny"] for x in daily_records])

    # Latest day hourly DA vs RT vs TOU comparison
    latest_rows = by_day[sorted(by_day.keys())[-1]]
    hourly_lmp = [
        {
            "hour": r["timestamp"][11:16],
            "tou_cny": r["tou_price_cny"],
            "da_lmp_cny": r["da_lmp_cny"],
            "rt_lmp_cny": r["rt_lmp_cny"],
            "cfd_strike_cny": cfd_strike_cny,
        }
        for r in latest_rows
    ]

    return {
        "window_days": len(daily_records),
        "end_day": target_end,
        "cfd_ratio_pct": cfd_ratio_pct,
        "cfd_strike_cny": cfd_strike_cny,
        "capacity_split": {
            "total_bess_kw": float(a["battery_power_kw"]),
            "arbitrage_kw": round(arb_power_kw, 0),
            "vpp_ancillary_kw": round(vpp_power_kw, 0),
            "no_double_counting": True,
        },
        "kpis": {
            "cum_merchant_cny": round(cum_merchant, 1),
            "cum_hedged_cny": round(cum_hedged, 1),
            "neg_price_hours": neg_hours_total,
            "neg_capture_cny": round(neg_capture_cny_total, 1),
            "vpp_ancillary_cny": round(vpp_revenue_total, 1),
            "imbalance_penalty_cny": round(imbalance_penalty_total, 1),
            "volatility_reduction_pct": round((1.0 - hedge_stats["std"] / max(1.0, merch_stats["std"])) * 100.0, 1),
        },
        "merchant_risk": merch_stats,
        "hedged_risk": hedge_stats,
        "daily_series": daily_records,
        "latest_hourly_lmp": hourly_lmp,
    }

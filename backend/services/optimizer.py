"""LP-MPC global energy dispatch optimizer (HiGHS) and Cost-Carbon Pareto frontier.

Uses SciPy's HiGHS linear programming solver when available (typically <5 ms for
a 24-hour horizon), with exact physical constraints:
  - Hourly power balance: pv + wind + import + discharge = load + charge + export
  - Battery energy dynamics: E[t+1] = E[t] + ce * charge[t] - discharge[t] / de
  - SOC bounds & terminal SOC recovery: E[T] == E[0]
  - Power limits & grid import capacity cap (with high-penalty slack so infeasible
    cases remain solvable and explicitly report exact grid violations)
"""
from __future__ import annotations

try:
    import numpy as np
    from scipy.optimize import linprog
    HAS_SCIPY = True
except Exception:  # pragma: no cover - optional fallback for minimal environments
    np = None
    linprog = None
    HAS_SCIPY = False


def solve_lp_dispatch(
    rows,
    a,
    pv_scale=1.0,
    load_scale=1.0,
    capacity=None,
    carbon_price_cny_t=0.0,
    enforce_grid_limit=True,
    uncertainty_margin_kw=0.0,
):
    """Solve 24h (or multi-day) optimal dispatch via LP-MPC (or Uncertainty-Aware Robust LP-MPC).

    When uncertainty_margin_kw > 0, enforces an additional worst-case grid headroom reserve
    (imp[t] <= max(0, grid_limit - uncertainty_margin_kw)) and tighter SOC safety buffer so
    the schedule remains physically feasible under Conformal P90 net-load spikes.
    Returns (series, meta) where series matches operations.dispatch() schema.
    """
    n = len(rows)
    cap = a["battery_capacity_kwh"] if capacity is None else float(capacity)
    if n == 0 or not HAS_SCIPY:
        return None, {"solver": "unavailable"}

    ce = float(a["charge_efficiency"])
    de = float(a["discharge_efficiency"])
    p_max = float(a["battery_power_kw"]) if cap > 0 else 0.0
    e_init = cap * float(a["soc_initial"])
    # In robust mode, tighten SOC bounds slightly (+3% reserve buffer) to absorb real-time forecast error
    robust_soc_pad = 0.03 * cap if uncertainty_margin_kw > 0 and cap > 0 else 0.0
    e_min = min(e_init, cap * float(a["soc_min"]) + robust_soc_pad)
    e_max = max(e_init, cap * float(a["soc_max"]) - robust_soc_pad)
    deg = float(a["degradation_cny_kwh"])
    exp_price = float(a["export_cny_kwh"])
    grid_limit = float(a["grid_limit_kw"])
    effective_grid_limit = max(0.0, grid_limit - float(uncertainty_margin_kw)) if enforce_grid_limit else None
    grid_ef = float(a["grid_kgco2_kwh"])  # kgCO2 / kWh
    carbon_cny_per_kwh = (float(carbon_price_cny_t) / 1000.0) * grid_ef

    # Decision variables per hour t in [0..n-1]:
    #   0*n + t : charge[t]     in [0, p_max]
    #   1*n + t : discharge[t]  in [0, p_max]
    #   2*n + t : imp[t]        in [0, grid_limit] (or unbounded if not enforced)
    #   3*n + t : exp[t]        in [0, +inf)
    #   4*n + t : slack[t]      in [0, +inf)  (grid overload slack, heavily penalized)
    #   5*n + t : energy[t+1]   in [e_min, e_max], with energy[n] == e_init
    num_vars = 6 * n
    c = np.zeros(num_vars, dtype=float)
    bounds = []

    overload_penalty = 1e4  # CNY/kWh - strictly prioritizes feasibility over cost

    for t, r in enumerate(rows):
        price = float(r["price_cny_kwh"])
        c[0 * n + t] = deg + 1e-6  # tiny tie-breaker prevents simultaneous ch/dis
        c[1 * n + t] = deg + 1e-6
        c[2 * n + t] = price + carbon_cny_per_kwh
        c[3 * n + t] = -exp_price
        c[4 * n + t] = price + carbon_cny_per_kwh + overload_penalty
        c[5 * n + t] = 0.0

    # Bounds
    for t in range(n):
        bounds.append((0.0, p_max))  # charge
    for t in range(n):
        bounds.append((0.0, p_max))  # discharge
    for t in range(n):
        bounds.append((0.0, effective_grid_limit))  # imp (with robust headroom reserve if enabled)
    for t in range(n):
        bounds.append((0.0, None))  # exp
    for t in range(n):
        bounds.append((0.0, None))  # slack
    for t in range(n):
        if t == n - 1:
            bounds.append((e_init, e_init))  # terminal SOC recovery
        else:
            bounds.append((e_min, e_max))

    # Equality constraints (2*n rows):
    # 1) Power balance: imp + slack - exp - charge + discharge == load - pv - wind
    # 2) Energy dynamics: E[t+1] - E[t] - ce*charge + (1/de)*discharge == 0
    A_eq = np.zeros((2 * n, num_vars), dtype=float)
    b_eq = np.zeros(2 * n, dtype=float)

    for t, r in enumerate(rows):
        load = float(r["load_kw"]) * load_scale
        pv = float(r["pv_kw"]) * pv_scale
        wind = float(r["wind_kw"])
        net = load - pv - wind

        # Row t: power balance
        A_eq[t, 0 * n + t] = -1.0   # -charge
        A_eq[t, 1 * n + t] = 1.0    # +discharge
        A_eq[t, 2 * n + t] = 1.0    # +imp
        A_eq[t, 3 * n + t] = -1.0   # -exp
        A_eq[t, 4 * n + t] = 1.0    # +slack
        b_eq[t] = net

        # Row n + t: battery state transition
        row_e = n + t
        A_eq[row_e, 5 * n + t] = 1.0       # +E[t+1]
        A_eq[row_e, 0 * n + t] = -ce       # -ce * charge
        A_eq[row_e, 1 * n + t] = 1.0 / de  # +(1/de) * discharge
        if t == 0:
            b_eq[row_e] = e_init
        else:
            A_eq[row_e, 5 * n + (t - 1)] = -1.0  # -E[t]
            b_eq[row_e] = 0.0

    res = linprog(c, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not res.success or res.x is None:
        return None, {"solver": "highs", "status": res.message}

    x = res.x
    # Shadow prices (marginal electricity cost) from power balance equality duals
    duals = getattr(res, "eqlin", None)
    marginals = duals.marginals[:n] if duals is not None and getattr(duals, "marginals", None) is not None else [0.0] * n

    series = []
    for t, row in enumerate(rows):
        load = float(row["load_kw"]) * load_scale
        pv = float(row["pv_kw"]) * pv_scale
        wind = float(row["wind_kw"])
        charge = max(0.0, float(x[0 * n + t]))
        discharge = max(0.0, float(x[1 * n + t]))
        # Clean numerical noise (< 1e-9)
        if charge < 1e-9:
            charge = 0.0
        if discharge < 1e-9:
            discharge = 0.0
        # Enforce strict complementarity if both tiny
        if charge > 0.0 and discharge > 0.0:
            if charge >= discharge:
                charge -= discharge
                discharge = 0.0
            else:
                discharge -= charge
                charge = 0.0
        imported = max(0.0, float(x[2 * n + t]) + float(x[4 * n + t]))
        exported = max(0.0, float(x[3 * n + t]))
        energy = float(x[5 * n + t])
        cost = imported * float(row["price_cny_kwh"]) - exported * exp_price + (charge + discharge) * deg
        series.append({
            **row,
            "load_kw": load,
            "pv_kw": pv,
            "charge_kw": charge,
            "discharge_kw": discharge,
            "grid_import_kw": imported,
            "grid_export_kw": exported,
            "soc": (energy / cap * 100.0) if cap > 0 else 0.0,
            "cost_cny": cost,
            "scope1_kg": float(row["gas_m3"]) * float(a["gas_kgco2_m3"]),
            "scope2_kg": imported * grid_ef,
            "balance_error_kw": pv + wind + imported + discharge - load - charge - exported,
            "shadow_price_cny_kwh": round(float(abs(marginals[t])), 4),
        })

    meta = {
        "solver": "HiGHS LP-MPC",
        "carbon_price_cny_t": float(carbon_price_cny_t),
        "optimal_objective": round(float(res.fun), 4),
        "iterations": int(getattr(res, "nit", 0)),
    }
    return series, meta


def compute_pareto_frontier(rows, a, summarize_fn, dispatch_fn, pv_scale=1.0, load_scale=1.0, capacity=None):
    """Sweep carbon shadow prices to trace the Cost vs. Carbon Pareto Frontier."""
    carbon_prices = [0, 80, 200, 450, 800, 1400, 2500, 4500]
    frontier = []
    seen = set()
    for lam in carbon_prices:
        plan, meta = solve_lp_dispatch(rows, a, pv_scale, load_scale, capacity, carbon_price_cny_t=lam)
        if plan is None:
            continue
        s = summarize_fn(plan)
        key = (round(s["cost_cny"], 2), round(s["carbon_t"], 4))
        if key in seen:
            continue
        seen.add(key)
        frontier.append({
            "carbon_price_cny_t": lam,
            "cost_cny": round(s["cost_cny"], 2),
            "carbon_t": round(s["carbon_t"], 4),
            "peak_kw": round(s["peak_kw"], 1),
            "self_consumption": round(s["self_consumption"], 2),
            "feasible": s["peak_kw"] <= a["grid_limit_kw"] + 1e-6,
            "solver": meta["solver"],
        })

    # Compare against heuristic strategies and no-battery baseline
    benchmarks = []
    for strat, label in (
        ("baseline", "无储能基线"),
        ("balanced", "启发式 · 综合平衡"),
        ("economic", "启发式 · 经济优先"),
        ("carbon", "启发式 · 低碳优先"),
    ):
        plan = dispatch_fn(rows, a, strat, pv_scale, load_scale, capacity)
        s = summarize_fn(plan)
        benchmarks.append({
            "strategy": strat,
            "label": label,
            "cost_cny": round(s["cost_cny"], 2),
            "carbon_t": round(s["carbon_t"], 4),
            "peak_kw": round(s["peak_kw"], 1),
            "feasible": s["peak_kw"] <= a["grid_limit_kw"] + 1e-6,
        })

    return {"frontier": frontier, "benchmarks": benchmarks, "solver_available": HAS_SCIPY}

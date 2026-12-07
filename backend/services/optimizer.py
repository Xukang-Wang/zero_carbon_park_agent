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
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp
    HAS_SCIPY = True
except Exception:  # pragma: no cover - optional fallback for minimal environments
    np = None
    linprog = None
    milp = None
    Bounds = None
    LinearConstraint = None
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


def solve_milp_dispatch(
    rows,
    a,
    pv_scale: float = 1.0,
    load_scale: float = 1.0,
    capacity: float | None = None,
    carbon_price_cny_t: float = 0.0,
    electrolyzer_kw: float = 800.0,
    h2_price_cny_kg: float = 28.0,
    h2_kwh_per_kg: float = 54.0,
    startup_cost_cny: float = 45.0,
    anti_backflow_ratio: float | None = 0.20,
):
    """Multi-energy MILP Unit Commitment (HiGHS milp):
    - Binary BESS exclusivity (u_ch + u_dis <= 1)
    - Binary PEM Electrolyzer commitment z[t] in {0,1} with 20% min load + startup cost v[t] >= z[t] - z[t-1]
    - Optional 650-doc anti-backflow export cap (sum(export) <= anti_backflow_ratio * sum(pv + wind))
    """
    import time
    t0 = time.perf_counter()
    n = len(rows)
    cap = float(a["battery_capacity_kwh"]) if capacity is None else float(capacity)
    if n == 0 or not HAS_SCIPY or milp is None:
        return None, {"solver": "unavailable"}

    ce = float(a["charge_efficiency"])
    de = float(a["discharge_efficiency"])
    p_max = float(a["battery_power_kw"]) if cap > 0 else 0.0
    e_init = cap * float(a["soc_initial"])
    e_min = cap * float(a["soc_min"])
    e_max = cap * float(a["soc_max"])
    deg = float(a["degradation_cny_kwh"])
    exp_price = float(a["export_cny_kwh"])
    grid_limit = float(a["grid_limit_kw"])
    grid_ef = float(a["grid_kgco2_kwh"])
    carbon_cny_kwh = (float(carbon_price_cny_t) / 1000.0) * grid_ef
    h2_rev_per_kwh = float(h2_price_cny_kg) / max(1.0, float(h2_kwh_per_kg))
    p_h2_max = max(0.0, float(electrolyzer_kw))
    p_h2_min = 0.20 * p_h2_max

    # Variables per hour t (11 blocks * n):
    # 0: ch, 1: dis, 2: imp, 3: exp, 4: slack, 5: E[t+1], 6: p_h2,
    # 7: u_ch (bin), 8: u_dis (bin), 9: z_h2 (bin), 10: v_start (cont in [0,1])
    num_vars = 11 * n
    c = np.zeros(num_vars, dtype=float)
    lb = np.zeros(num_vars, dtype=float)
    ub = np.full(num_vars, np.inf, dtype=float)
    integrality = np.zeros(num_vars, dtype=int)

    for t, r in enumerate(rows):
        price = float(r["price_cny_kwh"])
        c[0 * n + t] = deg + 1e-5
        c[1 * n + t] = deg + 1e-5
        c[2 * n + t] = price + carbon_cny_kwh
        c[3 * n + t] = -exp_price
        c[4 * n + t] = price + carbon_cny_kwh + 1e4
        c[6 * n + t] = -h2_rev_per_kwh
        c[10 * n + t] = float(startup_cost_cny)

        ub[0 * n + t] = p_max
        ub[1 * n + t] = p_max
        ub[2 * n + t] = grid_limit
        ub[6 * n + t] = p_h2_max
        if t == n - 1:
            lb[5 * n + t] = e_init
            ub[5 * n + t] = e_init
        else:
            lb[5 * n + t] = e_min
            ub[5 * n + t] = e_max

        # Binary variables
        for blk in (7, 8, 9):
            ub[blk * n + t] = 1.0
            integrality[blk * n + t] = 1
        ub[10 * n + t] = 1.0

    # Build linear constraints
    rows_A = []
    rows_lb = []
    rows_ub = []

    def add_con(coeffs: dict[int, float], low: float, high: float):
        vec = np.zeros(num_vars, dtype=float)
        for idx, val in coeffs.items():
            vec[idx] = val
        rows_A.append(vec)
        rows_lb.append(low)
        rows_ub.append(high)

    total_ren = 0.0
    for t, r in enumerate(rows):
        load = float(r["load_kw"]) * load_scale
        pv = float(r["pv_kw"]) * pv_scale
        wind = float(r["wind_kw"])
        total_ren += pv + wind
        net = load - pv - wind

        # 1) Power balance: imp + slack - exp - ch + dis - p_h2 == net
        add_con({
            2 * n + t: 1.0, 4 * n + t: 1.0, 3 * n + t: -1.0,
            0 * n + t: -1.0, 1 * n + t: 1.0, 6 * n + t: -1.0,
        }, net, net)

        # 2) Battery energy dynamics
        econ = {5 * n + t: 1.0, 0 * n + t: -ce, 1 * n + t: 1.0 / de}
        if t == 0:
            add_con(econ, e_init, e_init)
        else:
            econ[5 * n + (t - 1)] = -1.0
            add_con(econ, 0.0, 0.0)

        # 3) Strict charge/discharge exclusivity: ch <= p_max*u_ch, dis <= p_max*u_dis, u_ch + u_dis <= 1
        add_con({0 * n + t: 1.0, 7 * n + t: -p_max}, -np.inf, 0.0)
        add_con({1 * n + t: 1.0, 8 * n + t: -p_max}, -np.inf, 0.0)
        add_con({7 * n + t: 1.0, 8 * n + t: 1.0}, -np.inf, 1.0)

        # 4) Electrolyzer min/max load: p_h2 - p_h2_min*z >= 0, p_h2 - p_h2_max*z <= 0
        if p_h2_max > 0:
            add_con({6 * n + t: 1.0, 9 * n + t: -p_h2_min}, 0.0, np.inf)
            add_con({6 * n + t: 1.0, 9 * n + t: -p_h2_max}, -np.inf, 0.0)
            # Startup indicator: v[t] >= z[t] - z[t-1]
            if t == 0:
                add_con({10 * n + t: 1.0, 9 * n + t: -1.0}, 0.0, np.inf)
            else:
                add_con({10 * n + t: 1.0, 9 * n + t: -1.0, 9 * n + (t - 1): 1.0}, 0.0, np.inf)

    # 5) Optional 650-doc anti-backflow cap
    if anti_backflow_ratio is not None and total_ren > 0:
        cap_exp = float(anti_backflow_ratio) * total_ren
        add_con({3 * n + t: 1.0 for t in range(n)}, -np.inf, cap_exp)

    res = milp(
        c=c,
        integrality=integrality,
        bounds=Bounds(lb, ub),
        constraints=LinearConstraint(np.vstack(rows_A), rows_lb, rows_ub),
    )
    if not res.success or res.x is None:
        return None, {"solver": "HiGHS MILP", "status": res.message}

    x = res.x
    series = []
    h2_total_kwh = 0.0
    h2_startups = 0
    for t, row in enumerate(rows):
        load = float(row["load_kw"]) * load_scale
        pv = float(row["pv_kw"]) * pv_scale
        wind = float(row["wind_kw"])
        ch = max(0.0, float(x[0 * n + t]))
        dis = max(0.0, float(x[1 * n + t]))
        imp = max(0.0, float(x[2 * n + t]) + float(x[4 * n + t]))
        exp = max(0.0, float(x[3 * n + t]))
        energy = float(x[5 * n + t])
        p_h2 = max(0.0, float(x[6 * n + t]))
        z_h2 = int(round(float(x[9 * n + t])))
        v_st = int(round(float(x[10 * n + t])))
        h2_total_kwh += p_h2
        h2_startups += v_st

        # Net operational cost excluding hydrogen sales (reported separately for clarity)
        cost = imp * float(row["price_cny_kwh"]) - exp * exp_price + (ch + dis) * deg + v_st * startup_cost_cny
        series.append({
            **row,
            "load_kw": load,
            "pv_kw": pv,
            "charge_kw": round(ch, 3),
            "discharge_kw": round(dis, 3),
            "grid_import_kw": round(imp, 3),
            "grid_export_kw": round(exp, 3),
            "electrolyzer_kw": round(p_h2, 2),
            "electrolyzer_on": z_h2,
            "soc": (energy / cap * 100.0) if cap > 0 else 0.0,
            "cost_cny": cost,
            "scope1_kg": float(row["gas_m3"]) * float(a["gas_kgco2_m3"]),
            "scope2_kg": imp * grid_ef,
            "balance_error_kw": pv + wind + imp + dis - load - ch - exp - p_h2,
        })

    h2_kg = h2_total_kwh / max(1.0, float(h2_kwh_per_kg))
    meta = {
        "solver": "HiGHS MILP (0/1 机组组合)",
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "mip_gap": round(float(getattr(res, "mip_gap", 0.0) or 0.0), 6),
        "electrolyzer_kwh": round(h2_total_kwh, 1),
        "hydrogen_kg": round(h2_kg, 2),
        "hydrogen_revenue_cny": round(h2_kg * h2_price_cny_kg, 2),
        "electrolyzer_startups": h2_startups,
        "anti_backflow_cap_pct": round(anti_backflow_ratio * 100.0, 0) if anti_backflow_ratio is not None else None,
        "exclusivity_verified": all(r["charge_kw"] * r["discharge_kw"] < 1e-4 for r in series),
    }
    return series, meta


def solve_stochastic_cvar(
    rows,
    a,
    beta: float = 0.6,
    alpha: float = 0.90,
    pv_scale: float = 1.0,
    load_scale: float = 1.0,
    capacity: float | None = None,
):
    """Two-Stage Stochastic Programming + Rockafellar-Uryasev CVaR risk-averse dispatch.

    Stage 1: Day-ahead grid import commitment P_da[t].
    Stage 2: Scenario-specific recourse (battery charge/discharge, real-time upward/downward imbalance).
    Minimizes E[Cost] + beta * CVaR_alpha(Cost).
    """
    import time
    t0 = time.perf_counter()
    n = len(rows)
    cap = float(a["battery_capacity_kwh"]) if capacity is None else float(capacity)
    if n == 0 or not HAS_SCIPY:
        return None

    scenarios = [
        {"id": "nominal", "name": "基准气象情景", "prob": 0.40, "pv_m": 1.00, "load_m": 1.00, "rt_up": 1.18, "rt_dn": 0.65},
        {"id": "cloud_drop", "name": "午间骤云光伏-30%", "prob": 0.20, "pv_m": 0.70, "load_m": 1.03, "rt_up": 1.32, "rt_dn": 0.60},
        {"id": "heatwave", "name": "高温尖峰负荷+14%", "prob": 0.15, "pv_m": 0.95, "load_m": 1.14, "rt_up": 1.42, "rt_dn": 0.62},
        {"id": "wind_surplus", "name": "高风过剩负电价", "prob": 0.15, "pv_m": 1.18, "load_m": 0.92, "rt_up": 1.10, "rt_dn": 0.35},
        {"id": "stress", "name": "极端复合(光-35%/荷+16%)", "prob": 0.10, "pv_m": 0.65, "load_m": 1.16, "rt_up": 1.55, "rt_dn": 0.55},
    ]

    ce = float(a["charge_efficiency"])
    de = float(a["discharge_efficiency"])
    p_max = float(a["battery_power_kw"]) if cap > 0 else 0.0
    e_init = cap * float(a["soc_initial"])
    e_min = cap * float(a["soc_min"])
    e_max = cap * float(a["soc_max"])
    deg = float(a["degradation_cny_kwh"])
    exp_price = float(a["export_cny_kwh"])
    grid_limit = float(a["grid_limit_kw"])

    def _solve_for_beta(b_val: float):
        S = len(scenarios)
        # Variables:
        # 0..n-1: p_da[t] (Stage 1 DA import)
        # For each scenario s in 0..S-1, block of 6*n vars:
        #   ch[s,t], dis[s,t], rt_buy[s,t], rt_sell[s,t], slack[s,t], E[s,t+1]
        # Plus CVaR auxiliary: eta (1 var), xi[s] (S vars)
        n_s = 6 * n
        idx_eta = n + S * n_s
        idx_xi = idx_eta + 1
        num_vars = idx_xi + S

        c = np.zeros(num_vars, dtype=float)
        bounds = []

        # Stage 1: p_da[t]
        for t, r in enumerate(rows):
            c[t] = float(r["price_cny_kwh"])
            bounds.append((0.0, grid_limit))

        # Stage 2 per scenario
        for s_idx, sc in enumerate(scenarios):
            base = n + s_idx * n_s
            prob = sc["prob"]
            for t, r in enumerate(rows):
                p_da_price = float(r["price_cny_kwh"])
                c[base + 0 * n + t] = prob * (deg + 1e-5)
                c[base + 1 * n + t] = prob * (deg + 1e-5)
                c[base + 2 * n + t] = prob * (p_da_price * sc["rt_up"])
                c[base + 3 * n + t] = -prob * min(exp_price, p_da_price * sc["rt_dn"])
                c[base + 4 * n + t] = prob * 1e4
            for t in range(n):
                bounds.append((0.0, p_max))
            for t in range(n):
                bounds.append((0.0, p_max))
            for t in range(n):
                bounds.append((0.0, None))
            for t in range(n):
                bounds.append((0.0, None))
            for t in range(n):
                bounds.append((0.0, None))
            for t in range(n):
                bounds.append((e_init, e_init) if t == n - 1 else (e_min, e_max))

        # CVaR vars: eta (unbounded), xi[s] >= 0
        c[idx_eta] = b_val
        bounds.append((None, None))
        for s_idx, sc in enumerate(scenarios):
            c[idx_xi + s_idx] = b_val * sc["prob"] / max(1e-6, 1.0 - alpha)
            bounds.append((0.0, None))

        # Equality constraints: 2 * n * S
        A_eq = np.zeros((2 * n * S, num_vars), dtype=float)
        b_eq = np.zeros(2 * n * S, dtype=float)
        eq_r = 0

        # Inequality constraints:
        # 1) Grid cap per scenario/hour: p_da[t] + rt_buy[s,t] <= grid_limit + slack[s,t]  (S * n rows)
        # 2) CVaR epigraph: Cost_s - eta - xi[s] <= 0 (S rows)
        A_ub = np.zeros((S * n + S, num_vars), dtype=float)
        b_ub = np.zeros(S * n + S, dtype=float)
        ub_r = 0

        for s_idx, sc in enumerate(scenarios):
            base = n + s_idx * n_s
            for t, r in enumerate(rows):
                load = float(r["load_kw"]) * load_scale * sc["load_m"]
                pv = float(r["pv_kw"]) * pv_scale * sc["pv_m"]
                wind = float(r["wind_kw"])
                net = load - pv - wind

                # Power balance: p_da + rt_buy + slack - rt_sell - ch + dis == net
                A_eq[eq_r, t] = 1.0
                A_eq[eq_r, base + 2 * n + t] = 1.0
                A_eq[eq_r, base + 4 * n + t] = 1.0
                A_eq[eq_r, base + 3 * n + t] = -1.0
                A_eq[eq_r, base + 0 * n + t] = -1.0
                A_eq[eq_r, base + 1 * n + t] = 1.0
                b_eq[eq_r] = net
                eq_r += 1

                # Battery transition
                A_eq[eq_r, base + 5 * n + t] = 1.0
                A_eq[eq_r, base + 0 * n + t] = -ce
                A_eq[eq_r, base + 1 * n + t] = 1.0 / de
                if t == 0:
                    b_eq[eq_r] = e_init
                else:
                    A_eq[eq_r, base + 5 * n + (t - 1)] = -1.0
                eq_r += 1

                # Grid limit: p_da + rt_buy - slack <= grid_limit
                A_ub[ub_r, t] = 1.0
                A_ub[ub_r, base + 2 * n + t] = 1.0
                A_ub[ub_r, base + 4 * n + t] = -1.0
                b_ub[ub_r] = grid_limit
                ub_r += 1

            # CVaR epigraph row for scenario s
            for t, r in enumerate(rows):
                p_da_price = float(r["price_cny_kwh"])
                A_ub[ub_r, t] = p_da_price
                A_ub[ub_r, base + 0 * n + t] = deg
                A_ub[ub_r, base + 1 * n + t] = deg
                A_ub[ub_r, base + 2 * n + t] = p_da_price * sc["rt_up"]
                A_ub[ub_r, base + 3 * n + t] = -min(exp_price, p_da_price * sc["rt_dn"])
                A_ub[ub_r, base + 4 * n + t] = 1e4
            A_ub[ub_r, idx_eta] = -1.0
            A_ub[ub_r, idx_xi + s_idx] = -1.0
            b_ub[ub_r] = 0.0
            ub_r += 1

        res = linprog(c, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
        if not res.success or res.x is None:
            return None

        x = res.x
        sc_costs = []
        for s_idx, sc in enumerate(scenarios):
            base = n + s_idx * n_s
            cost_s = 0.0
            peak_s = 0.0
            for t, r in enumerate(rows):
                p_da_p = float(r["price_cny_kwh"])
                p_da = float(x[t])
                ch = float(x[base + 0 * n + t])
                dis = float(x[base + 1 * n + t])
                rb = float(x[base + 2 * n + t])
                rs = float(x[base + 3 * n + t])
                sl = float(x[base + 4 * n + t])
                cost_s += p_da * p_da_p + (ch + dis) * deg + rb * p_da_p * sc["rt_up"] - rs * min(exp_price, p_da_p * sc["rt_dn"]) + sl * 1e4
                peak_s = max(peak_s, p_da + rb)
            sc_costs.append({
                "id": sc["id"],
                "name": sc["name"],
                "prob_pct": round(sc["prob"] * 100.0, 0),
                "cost_cny": round(cost_s, 2),
                "peak_kw": round(peak_s, 1),
            })

        exp_cost = sum(sc["prob"] * item["cost_cny"] for sc, item in zip(scenarios, sc_costs))
        eta = float(x[idx_eta])
        cvar_val = eta + sum(sc["prob"] * float(x[idx_xi + i]) for i, sc in enumerate(scenarios)) / max(1e-6, 1.0 - alpha)
        da_schedule = [
            {
                "hour": rows[t]["timestamp"][11:16],
                "da_commit_kw": round(float(x[t]), 1),
                "nominal_charge_kw": round(float(x[n + 0 * n + t]), 1),
                "nominal_discharge_kw": round(float(x[n + 1 * n + t]), 1),
                "nominal_soc_pct": round(float(x[n + 5 * n + t]) / max(1.0, cap) * 100.0, 1),
                "stress_rt_buy_kw": round(float(x[n + (S - 1) * n_s + 2 * n + t]), 1),
            }
            for t in range(n)
        ]
        return {
            "beta": b_val,
            "expected_cost_cny": round(exp_cost, 2),
            "var_cny": round(eta, 2),
            "cvar_cny": round(cvar_val, 2),
            "worst_case_cost_cny": round(max(s["cost_cny"] for s in sc_costs), 2),
            "scenarios": sc_costs,
            "schedule": da_schedule,
        }

    selected = _solve_for_beta(float(beta))
    frontier = []
    for bv in (0.0, 0.25, 0.5, 1.0, 1.5, 2.0):
        r = _solve_for_beta(bv)
        if r:
            frontier.append({
                "beta": bv,
                "expected_cost_cny": r["expected_cost_cny"],
                "cvar_cny": r["cvar_cny"],
                "worst_case_cost_cny": r["worst_case_cost_cny"],
            })

    return {
        "alpha": alpha,
        "selected": selected,
        "frontier": frontier,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 1),
        "method_note": "两阶段随机规划 + Rockafellar-Uryasev 线性 CVaR 建模：一阶段锁定日前购电计划，二阶段在 5 类极端气象情景下动态调用储能与实时调节。",
    }


def solve_dc_opf(
    load_multiplier: float = 1.0,
    pv_mw: float = 3.2,
    aidc_mw: float = 1.1,
    mfg_mw: float = 2.6,
    bess_dis_mw: float = 1.2,
    line_limit_scale: float = 1.0,
    grid_price_cny: float = 0.85,
):
    """6-Bus Zero-Carbon Park Microgrid DC Optimal Power Flow (DC-OPF) with Bus LMPs.

    Buses:
      0: BUS-PCC (110kV Grid Slack, base price grid_price_cny)
      1: BUS-PV  (Rooftop PV & Wind Farm, marginal cost 0.05 CNY/kWh)
      2: BUS-BESS (Shared Grid-Forming BESS, marginal cost 0.38 CNY/kWh)
      3: BUS-MFG (Precision Manufacturing Load)
      4: BUS-AIDC (Liquid-Cooled AIDC Compute Cluster)
      5: BUS-H2  (PEM Hydrogen & Water Aux Load)
    """
    if not HAS_SCIPY:
        return None

    buses = [
        {"id": "BUS-PCC", "name": "110kV 主网 PCC", "type": "slack", "x": 90, "y": 175, "load_mw": 0.0},
        {"id": "BUS-PV", "name": "风光聚合母线", "type": "gen", "x": 270, "y": 65, "load_mw": 0.0},
        {"id": "BUS-BESS", "name": "共享储能母线", "type": "storage", "x": 270, "y": 285, "load_mw": 0.0},
        {"id": "BUS-MFG", "name": "精密制造母线", "type": "load", "x": 510, "y": 75, "load_mw": round(mfg_mw * load_multiplier, 2)},
        {"id": "BUS-AIDC", "name": "AIDC 智算母线", "type": "load", "x": 510, "y": 215, "load_mw": round(aidc_mw * load_multiplier, 2)},
        {"id": "BUS-H2", "name": "氢水耦合母线", "type": "load", "x": 690, "y": 145, "load_mw": round(0.45 * load_multiplier, 2)},
    ]
    # (from, to, x_pu, thermal_limit_mw, label)
    lines = [
        (0, 1, 0.08, 3.8 * line_limit_scale, "L1 主网-风光联络"),
        (0, 2, 0.07, 3.6 * line_limit_scale, "L2 主网-储能主干"),
        (1, 3, 0.06, 2.4 * line_limit_scale, "L3 风光-制造馈线"),
        (2, 4, 0.05, 2.1 * line_limit_scale, "L4 储能-智算专线"),
        (1, 2, 0.09, 2.5 * line_limit_scale, "L5 站内柔性环网"),
        (3, 4, 0.07, 1.8 * line_limit_scale, "L6 制造-智算联络"),
        (3, 5, 0.08, 1.6 * line_limit_scale, "L7 制造-氢水馈线"),
        (4, 5, 0.08, 1.6 * line_limit_scale, "L8 智算-氢水馈线"),
    ]

    nb = len(buses)
    nl = len(lines)
    # Decision variables:
    # 0: g_pcc, 1: g_pv, 2: g_bess, 3..3+nb-1: theta[i], 3+nb..3+nb+nl-1: flow[l], last 3: load_shed at buses 3,4,5
    i_th = 3
    i_fl = i_th + nb
    i_sh = i_fl + nl
    n_vars = i_sh + 3

    c = np.zeros(n_vars, dtype=float)
    c[0] = grid_price_cny * 1000.0     # CNY / MWh
    c[1] = 50.0                        # PV marginal O&M
    c[2] = 380.0                       # BESS degradation/opportunity
    c[i_sh : i_sh + 3] = 6500.0        # Load shedding VOLL penalty

    bounds = [
        (0.0, 8.0),                     # g_pcc
        (0.0, max(0.0, pv_mw)),         # g_pv
        (0.0, max(0.0, bess_dis_mw)),   # g_bess
    ]
    for b in range(nb):
        bounds.append((0.0, 0.0) if b == 0 else (-1.5, 1.5))  # Bus 0 reference angle
    for _, _, _, fmax, _ in lines:
        bounds.append((-fmax, fmax))
    for _ in range(3):
        bounds.append((0.0, 5.0))

    # Equalities: nb nodal balance + nl DC flow equations (f_l - (theta_i - theta_j)/x_l == 0)
    A_eq = np.zeros((nb + nl, n_vars), dtype=float)
    b_eq = np.zeros(nb + nl, dtype=float)

    # Nodal balances: gen + shed - sum_out(flow) + sum_in(flow) == load
    A_eq[0, 0] = 1.0
    A_eq[1, 1] = 1.0
    A_eq[2, 2] = 1.0
    A_eq[3, i_sh + 0] = 1.0
    A_eq[4, i_sh + 1] = 1.0
    A_eq[5, i_sh + 2] = 1.0

    for b_idx, bus in enumerate(buses):
        b_eq[b_idx] = bus["load_mw"]
    for l_idx, (u, v, x_pu, _, _) in enumerate(lines):
        A_eq[u, i_fl + l_idx] = -1.0
        A_eq[v, i_fl + l_idx] = 1.0
        # DC flow equation
        r_fl = nb + l_idx
        A_eq[r_fl, i_fl + l_idx] = 1.0
        A_eq[r_fl, i_th + u] = -1.0 / x_pu
        A_eq[r_fl, i_th + v] = 1.0 / x_pu
        b_eq[r_fl] = 0.0

    res = linprog(c, A_eq=A_eq, b_eq=b_eq, bounds=bounds, method="highs")
    if not res.success or res.x is None:
        return None

    x = res.x
    duals = res.eqlin.marginals[:nb] if getattr(res, "eqlin", None) is not None else np.zeros(nb)

    bus_results = []
    gen_map = {0: x[0], 1: x[1], 2: x[2], 3: 0.0, 4: 0.0, 5: 0.0}
    for b_idx, bus in enumerate(buses):
        lmp_kwh = round(abs(float(duals[b_idx])) / 1000.0, 3)
        congestion = round(lmp_kwh - grid_price_cny, 3)
        bus_results.append({
            **bus,
            "gen_mw": round(float(gen_map[b_idx]), 2),
            "angle_deg": round(float(np.degrees(x[i_th + b_idx])), 2),
            "lmp_cny_kwh": lmp_kwh,
            "congestion_cny_kwh": congestion,
        })

    line_results = []
    congested_count = 0
    for l_idx, (u, v, x_pu, fmax, label) in enumerate(lines):
        fl = float(x[i_fl + l_idx])
        util = abs(fl) / max(1e-6, fmax) * 100.0
        is_cong = util >= 98.5
        if is_cong:
            congested_count += 1
        line_results.append({
            "id": f"L{l_idx + 1}",
            "label": label,
            "source": buses[u]["id"],
            "target": buses[v]["id"],
            "flow_mw": round(fl, 2),
            "limit_mw": round(fmax, 2),
            "utilization_pct": round(util, 1),
            "congested": is_cong,
            "x_pu": x_pu,
        })

    lmps = [b["lmp_cny_kwh"] for b in bus_results]
    return {
        "buses": bus_results,
        "lines": line_results,
        "total_cost_cny_h": round(float(res.fun), 1),
        "load_shed_mw": round(float(sum(x[i_sh : i_sh + 3])), 3),
        "congested_lines": congested_count,
        "lmp_spread_cny_kwh": round(max(lmps) - min(lmps), 3),
        "physics_note": "基于 6 母线 8 支路直流最优潮流（DC-OPF）求解，各母线节点边际电价 LMP 由功率平衡对偶乘子直接导出；支路触及热稳定上限时自动产生阻塞价差。",
    }


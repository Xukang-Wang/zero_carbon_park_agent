"""Advanced REST API router: unified DB, CQR forecasting, MILP/CVaR/DC-OPF,
signal diagnostics, direct-green 650/1192 + CBAM, project finance, spot backtest,
closed-loop shadow governance, and AgentOps observability."""
from __future__ import annotations

from typing import Any, Literal, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field, constr

from backend.services import (
    agent_ops,
    closed_loop,
    direct_green,
    forecasting_engine,
    operations as op,
    optimizer,
    park_db,
    project_finance,
    signal_diagnostics,
    spot_market,
)

router = APIRouter(prefix="/api/v1/advanced", tags=["前沿算法与闭环治理"])


def _checked(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc


# ==================== 1. UNIFIED DATABASE ====================

@router.get("/database/stats")
def database_stats():
    return _checked(park_db.database_stats)


@router.get("/database/scenarios")
def database_scenarios():
    return {"scenarios": _checked(park_db.list_scenario_days), "days": _checked(park_db.list_days)}


class RebuildDBRequest(BaseModel):
    seed: int = Field(default=42, ge=1, le=99999)


@router.post("/database/rebuild")
def rebuild_database(body: RebuildDBRequest):
    from scripts.build_park_database import build_database
    info = _checked(build_database, seed=body.seed, total_days=90, write_operations_json=True)
    park_db.record_audit("系统管理员", "database", "rebuild_physical_db", f"seed-{body.seed}", info)
    return {**info, "stats": park_db.database_stats()}


# ==================== 2. PROBABILISTIC FORECASTING ====================

@router.get("/forecast/probabilistic")
def probabilistic_forecast(
    day: Optional[str] = None,
    target: Literal["load_kw", "pv_kw", "wind_kw"] = "load_kw",
):
    res = _checked(forecasting_engine.run_probabilistic_forecast, day=day, target=target)
    park_db.record_agent_metric("forecast_cqr", "概率预测 Agent", res["elapsed_ms"], tool_count=3)
    return res


# ==================== 3. SIGNAL DIAGNOSTICS ====================

@router.get("/diagnostics/ekf")
def diagnostics_ekf(
    day: Optional[str] = None,
    fault_mode: Literal["healthy", "resistance_jump", "micro_short"] = "healthy",
    init_soc_error_pct: float = Query(14.0, ge=-25.0, le=25.0),
):
    return _checked(signal_diagnostics.run_ekf_soc_estimation, day=day, fault_mode=fault_mode, init_soc_error_pct=init_soc_error_pct)


@router.get("/diagnostics/fft")
def diagnostics_fft(
    fault_mode: Literal["healthy", "outer_race_bpfo", "unbalance_1x"] = "outer_race_bpfo",
    rpm: float = Query(1500.0, ge=600.0, le=3600.0),
):
    return _checked(signal_diagnostics.run_fft_bearing_diagnosis, fault_mode=fault_mode, rpm=rpm)


@router.get("/diagnostics/hysteresis")
def diagnostics_hysteresis(day: Optional[str] = None):
    return _checked(signal_diagnostics.run_multivariate_anomaly_hysteresis, day=day)


# ==================== 4. MILP / CVaR / DC-OPF ====================

class MilpRequest(BaseModel):
    day: Optional[str] = None
    pv_scale: float = Field(default=1.0, ge=0.5, le=2.0)
    load_scale: float = Field(default=1.0, ge=0.5, le=1.5)
    capacity_kwh: float = Field(default=5000.0, ge=0.0, le=20000.0)
    carbon_price_cny_t: float = Field(default=120.0, ge=0.0, le=4500.0)
    electrolyzer_kw: float = Field(default=800.0, ge=0.0, le=2500.0)
    anti_backflow_cap: bool = True


@router.post("/optimizer/milp")
def run_milp(body: MilpRequest):
    def _exec():
        source = op.read_source()
        rows, _ = op.select_rows(source, body.day)
        a = source["assumptions"]
        series, meta = optimizer.solve_milp_dispatch(
            rows, a,
            pv_scale=body.pv_scale,
            load_scale=body.load_scale,
            capacity=body.capacity_kwh,
            carbon_price_cny_t=body.carbon_price_cny_t,
            electrolyzer_kw=body.electrolyzer_kw,
            anti_backflow_ratio=0.20 if body.anti_backflow_cap else None,
        )
        if series is None:
            raise ValueError("MILP 求解器不可行或不可用")
        base_summary = op.summarize(op.dispatch(rows, a, "baseline", body.pv_scale, body.load_scale, body.capacity_kwh))
        lp_summary = op.summarize(op.dispatch(rows, a, "optimal", body.pv_scale, body.load_scale, body.capacity_kwh, body.carbon_price_cny_t))
        milp_summary = op.summarize(series)
        park_db.record_agent_metric("optimizer_milp", "MILP 运筹 Agent", meta.get("elapsed_ms", 12.0), tool_count=1)
        return {
            "day": rows[0]["timestamp"][:10],
            "meta": meta,
            "baseline": base_summary,
            "lp_summary": lp_summary,
            "milp_summary": milp_summary,
            "net_benefit_with_h2_cny": round(base_summary["cost_cny"] - milp_summary["cost_cny"] + meta["hydrogen_revenue_cny"], 2),
            "series": series,
        }
    return _checked(_exec)


class CvarRequest(BaseModel):
    day: Optional[str] = None
    beta: float = Field(default=0.6, ge=0.0, le=2.0)
    alpha: float = Field(default=0.90, ge=0.75, le=0.99)
    pv_scale: float = Field(default=1.0, ge=0.5, le=2.0)
    load_scale: float = Field(default=1.0, ge=0.5, le=1.5)
    capacity_kwh: float = Field(default=5000.0, ge=0.0, le=20000.0)


@router.post("/optimizer/cvar")
def run_cvar(body: CvarRequest):
    def _exec():
        source = op.read_source()
        rows, _ = op.select_rows(source, body.day)
        res = optimizer.solve_stochastic_cvar(
            rows, source["assumptions"],
            beta=body.beta, alpha=body.alpha,
            pv_scale=body.pv_scale, load_scale=body.load_scale, capacity=body.capacity_kwh,
        )
        if res is None:
            raise ValueError("随机 CVaR 求解失败")
        park_db.record_agent_metric("optimizer_cvar", "随机规划 Agent", res["elapsed_ms"], tool_count=1)
        return {"day": rows[0]["timestamp"][:10], **res}
    return _checked(_exec)


class DcOpfRequest(BaseModel):
    load_multiplier: float = Field(default=1.0, ge=0.6, le=1.6)
    pv_mw: float = Field(default=3.2, ge=0.0, le=5.5)
    aidc_mw: float = Field(default=1.1, ge=0.2, le=2.5)
    mfg_mw: float = Field(default=2.6, ge=0.8, le=4.5)
    bess_dis_mw: float = Field(default=1.2, ge=0.0, le=2.5)
    line_limit_scale: float = Field(default=1.0, ge=0.5, le=1.5)
    grid_price_cny: float = Field(default=0.85, ge=0.2, le=2.0)


@router.post("/optimizer/dc-opf")
def run_dc_opf(body: DcOpfRequest):
    res = _checked(
        optimizer.solve_dc_opf,
        load_multiplier=body.load_multiplier,
        pv_mw=body.pv_mw,
        aidc_mw=body.aidc_mw,
        mfg_mw=body.mfg_mw,
        bess_dis_mw=body.bess_dis_mw,
        line_limit_scale=body.line_limit_scale,
        grid_price_cny=body.grid_price_cny,
    )
    if res is None:
        raise HTTPException(422, "DC-OPF 求解不可用")
    return res


# ==================== 5. DIRECT GREEN (650/1192) + CBAM ====================

@router.get("/direct-green/audit")
def direct_green_audit(
    day: Optional[str] = None,
    days: int = Query(7, ge=1, le=30),
    strategy: Literal["balanced", "economic", "carbon", "optimal", "robust"] = "optimal",
    reserved_grid_mw: float = Query(3.2, ge=1.0, le=5.0),
    internal_lcoe_cny: float = Query(0.24, ge=0.10, le=0.60),
    eu_ets_eur_t: float = Query(78.0, ge=30.0, le=160.0),
):
    return _checked(
        direct_green.evaluate_direct_green_and_cbam,
        day=day, days=days, strategy=strategy,
        reserved_grid_mw=reserved_grid_mw,
        internal_lcoe_cny=internal_lcoe_cny,
        eu_ets_eur_t=eu_ets_eur_t,
    )


# ==================== 6. PROJECT FINANCE & SPOT BACKTEST ====================

class FinanceRequest(BaseModel):
    pv_mw: float = Field(default=5.0, ge=1.0, le=20.0)
    wind_mw: float = Field(default=3.0, ge=0.0, le=15.0)
    bess_mwh: float = Field(default=5.0, ge=1.0, le=30.0)
    debt_ratio_pct: float = Field(default=70.0, ge=0.0, le=85.0)
    debt_rate_pct: float = Field(default=4.2, ge=2.0, le=9.0)
    equity_cost_pct: float = Field(default=9.0, ge=5.0, le=18.0)
    loan_years: int = Field(default=10, ge=5, le=15)
    ppa_ratio_pct: float = Field(default=70.0, ge=0.0, le=100.0)
    ppa_price_cny: float = Field(default=0.54, ge=0.25, le=1.10)
    merchant_price_cny: float = Field(default=0.62, ge=0.25, le=1.20)


@router.post("/finance/evaluate")
def finance_evaluate(body: FinanceRequest):
    return _checked(project_finance.evaluate_project_finance, **body.model_dump())


@router.get("/spot/backtest")
def spot_backtest(
    day: Optional[str] = None,
    days: int = Query(30, ge=7, le=60),
    cfd_ratio_pct: float = Query(60.0, ge=0.0, le=95.0),
    cfd_strike_cny: float = Query(0.58, ge=0.20, le=1.20),
    vpp_reserve_share_pct: float = Query(25.0, ge=0.0, le=60.0),
):
    return _checked(
        spot_market.run_spot_backtest,
        end_day=day, days=days,
        cfd_ratio_pct=cfd_ratio_pct,
        cfd_strike_cny=cfd_strike_cny,
        vpp_reserve_share_pct=vpp_reserve_share_pct,
    )


# ==================== 7. CLOSED-LOOP GOVERNANCE & AGENTOPS ====================

class CreateClosedLoopRequest(BaseModel):
    source_module: constr(strip_whitespace=True, min_length=1, max_length=60)
    title: constr(strip_whitespace=True, min_length=1, max_length=180)
    detail: constr(strip_whitespace=True, min_length=1, max_length=1500)
    day: str
    owner: constr(strip_whitespace=True, min_length=1, max_length=80) = "AI 调度值班长"
    severity: Literal["info", "warning", "critical"] = "warning"
    snapshot: dict[str, Any] = Field(default_factory=dict)


class AdvanceClosedLoopRequest(BaseModel):
    status: Literal["diagnosing", "verified", "approved_applied"]
    actor: constr(strip_whitespace=True, min_length=1, max_length=80)
    note: constr(strip_whitespace=True, min_length=1, max_length=1500)
    version: int = Field(ge=1)
    apply_shadow: bool = True


@router.get("/closed-loop/actions")
def list_closed_loop():
    return {
        "actions": _checked(closed_loop.list_actions),
        "active_shadow": _checked(closed_loop.get_active_shadow),
    }


@router.get("/closed-loop/active-shadow")
def active_shadow():
    return {"active_shadow": _checked(closed_loop.get_active_shadow)}


@router.post("/closed-loop/actions")
def create_closed_loop(body: CreateClosedLoopRequest):
    return _checked(
        closed_loop.create_action,
        source_module=body.source_module,
        title=body.title,
        detail=body.detail,
        day=body.day,
        owner=body.owner,
        severity=body.severity,
        snapshot=body.snapshot,
    )


@router.patch("/closed-loop/actions/{action_id}")
def advance_closed_loop(action_id: str, body: AdvanceClosedLoopRequest):
    try:
        return closed_loop.advance_action(
            action_id=action_id,
            target_status=body.status,
            actor=body.actor,
            note=body.note,
            version=body.version,
            apply_shadow=body.apply_shadow,
        )
    except KeyError as exc:
        raise HTTPException(404, str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/closed-loop/rollback-shadow")
def rollback_shadow():
    return _checked(closed_loop.rollback_shadow)


@router.get("/closed-loop/audits")
def closed_loop_audits(limit: int = Query(30, ge=5, le=100)):
    return {"audits": _checked(closed_loop.list_audit_events, limit=limit)}


@router.get("/agentops/summary")
def agentops_summary():
    return _checked(agent_ops.build_agentops_summary)

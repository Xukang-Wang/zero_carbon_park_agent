import asyncio
import json
import threading
from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field, constr
from backend.services import operations as service
from backend.services import operations_workflow as workflow
from backend.services import work_orders
from backend.services import panorama as panorama_service

router = APIRouter(prefix="/api/v1/operations", tags=["园区分析工作台"])


class WorkOrderRequest(BaseModel):
    day: str
    alert_index: int = Field(ge=0)
    owner: constr(strip_whitespace=True, min_length=1, max_length=80)


class TransitionRequest(BaseModel):
    status: Literal['in_progress', 'resolved', 'closed']
    actor: constr(strip_whitespace=True, min_length=1, max_length=80)
    note: constr(strip_whitespace=True, min_length=1, max_length=2000)
    version: int = Field(ge=1)


@router.get('/work-orders')
def list_work_orders():
    return work_orders.list_orders()


@router.post('/work-orders')
def create_work_order(body: WorkOrderRequest):
    source = checked(service.overview, body.day)
    return checked(work_orders.create, source, body.alert_index, body.owner)


@router.patch('/work-orders/{order_id}')
def update_work_order(order_id: str, body: TransitionRequest):
    try:
        return work_orders.transition(order_id, body.status, body.actor, body.note, body.version)
    except KeyError as exc:
        raise HTTPException(404, '工单不存在') from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc


class ScenarioRequest(BaseModel):
    day: Optional[str] = None
    strategy: Literal["balanced", "economic", "carbon", "optimal", "robust"] = "balanced"
    pv_scale: float = Field(default=1, ge=.5, le=2, allow_inf_nan=False)
    load_scale: float = Field(default=1, ge=.5, le=1.5, allow_inf_nan=False)
    capacity_kwh: float = Field(default=5000, ge=0, le=20000, allow_inf_nan=False)
    carbon_price_cny_t: float = Field(default=0, ge=0, le=10000, allow_inf_nan=False)


class ParetoRequest(BaseModel):
    day: Optional[str] = None
    pv_scale: float = Field(default=1, ge=.5, le=2, allow_inf_nan=False)
    load_scale: float = Field(default=1, ge=.5, le=1.5, allow_inf_nan=False)
    capacity_kwh: float = Field(default=5000, ge=0, le=20000, allow_inf_nan=False)


class AIDCSynergyRequest(BaseModel):
    day: Optional[str] = None
    it_load_kw: float = Field(default=800, ge=50, le=5000, allow_inf_nan=False)
    trainable_pct: float = Field(default=40, ge=0, le=80, allow_inf_nan=False)
    dvfs_cap_pct: float = Field(default=15, ge=0, le=25, allow_inf_nan=False)
    pue: float = Field(default=1.20, ge=1.05, le=1.8, allow_inf_nan=False)
    liquid_heat_recovery: bool = True


class RunRequest(BaseModel):
    day: Optional[str] = None
    strategy: Literal["balanced", "economic", "carbon", "optimal", "robust"] = "balanced"
    reflexion: bool = False


def checked(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(503, "模拟数据尚未生成，请运行 scripts/generate_operations_data.py") from exc


@router.get("/overview")
def overview(day: Optional[str] = None, days: int = Query(1, ge=1, le=30)):
    return checked(service.overview, day, days)


@router.get("/panorama")
def get_panorama(day: Optional[str] = None):
    return checked(panorama_service.build_panorama, day)


@router.get("/lineage-trace")
def get_lineage_trace(node_id: str = Query("WWTP-01")):
    return checked(panorama_service.trace_lineage, node_id)


class SOPDraftRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    detail: str = Field(default="", max_length=1000)
    status: str = Field(default="pending", max_length=40)


@router.post("/work-orders/ai-sop")
def draft_work_order_sop(body: SOPDraftRequest):
    return panorama_service.generate_order_sop(body.title, body.detail, body.status)


@router.post("/scenario")
def scenario(body: ScenarioRequest):
    return checked(
        service.scenario,
        body.day,
        body.strategy,
        body.pv_scale,
        body.load_scale,
        body.capacity_kwh,
        body.carbon_price_cny_t,
    )


@router.post("/pareto")
def pareto(body: ParetoRequest):
    return checked(service.pareto, body.day, body.pv_scale, body.load_scale, body.capacity_kwh)


@router.post("/aidc-synergy")
def aidc_synergy(body: AIDCSynergyRequest):
    from backend.services import domain_extensions as ext
    def _run():
        data = service.read_source()
        rows, _ = service.select_rows(data, body.day)
        plan = service.dispatch(rows, data["assumptions"], "optimal")
        return ext.evaluate_aidc_compute_synergy(
            plan, data["assumptions"],
            it_load_kw=body.it_load_kw,
            trainable_pct=body.trainable_pct,
            dvfs_cap_pct=body.dvfs_cap_pct,
            pue=body.pue,
            liquid_heat_recovery=body.liquid_heat_recovery,
        )
    return checked(_run)


@router.get("/agents")
def agents():
    return {"nodes": workflow.AGENTS, "edges": [{"source": d, "target": n["id"]} for n in workflow.AGENTS for d in n["depends"]]}


@router.post("/runs")
def create_run(body: RunRequest):
    return checked(workflow.execute, body.day, body.strategy, body.reflexion)


@router.get("/runs/stream")
async def stream_run(
    request: Request,
    day: Optional[str] = None,
    strategy: Literal["balanced", "economic", "carbon", "optimal", "robust"] = "balanced",
    reflexion: bool = True,
):
    """Non-blocking async SSE stream of multi-agent DAG execution with disconnect & timeout protection."""
    loop = asyncio.get_running_loop()
    ev_queue: asyncio.Queue = asyncio.Queue()

    def push(kind, payload):
        loop.call_soon_threadsafe(ev_queue.put_nowait, (kind, payload))

    def runner():
        try:
            result = workflow.execute(
                day=day,
                strategy=strategy,
                reflexion=reflexion,
                on_event=lambda ev: push("agent_event", ev),
            )
            push("run_complete", result)
        except Exception as exc:
            push("run_error", {"detail": str(exc)})
        finally:
            push("eof", None)

    threading.Thread(target=runner, daemon=True).start()

    async def generate():
        deadline = loop.time() + 30.0
        while True:
            if await request.is_disconnected():
                break
            remaining = deadline - loop.time()
            if remaining <= 0:
                yield f"event: run_error\ndata: {json.dumps({'detail': '协同推演超时，已安全终止'}, ensure_ascii=False)}\n\n"
                break
            try:
                kind, payload = await asyncio.wait_for(ev_queue.get(), timeout=min(3.0, remaining))
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
                continue
            if kind == "eof":
                break
            yield f"event: {kind}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/runs")
def runs():
    return workflow.history()


@router.get("/runs/{run_id}")
def run(run_id: str):
    result = workflow.get_run(run_id)
    if not result:
        raise HTTPException(404, "运行记录不存在")
    return result

from typing import Literal, Optional
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from backend.services import operations as service
from backend.services import operations_workflow as workflow
from backend.services import work_orders
from pydantic import constr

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
    strategy: Literal["balanced", "economic", "carbon"] = "balanced"
    pv_scale: float = Field(default=1, ge=.5, le=2, allow_inf_nan=False)
    load_scale: float = Field(default=1, ge=.5, le=1.5, allow_inf_nan=False)
    capacity_kwh: float = Field(default=5000, ge=0, le=20000, allow_inf_nan=False)


class RunRequest(BaseModel):
    day: Optional[str] = None
    strategy: Literal["balanced", "economic", "carbon"] = "balanced"


def checked(fn, *args):
    try:
        return fn(*args)
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(503, "模拟数据尚未生成，请运行 scripts/generate_operations_data.py") from exc


@router.get("/overview")
def overview(day: Optional[str] = None, days: int = Query(1, ge=1, le=30)):
    return checked(service.overview, day, days)


@router.post("/scenario")
def scenario(body: ScenarioRequest):
    return checked(service.scenario, body.day, body.strategy, body.pv_scale, body.load_scale, body.capacity_kwh)


@router.get("/agents")
def agents():
    return {"nodes": workflow.AGENTS, "edges": [{"source": d, "target": n["id"]} for n in workflow.AGENTS for d in n["depends"]]}


@router.post("/runs")
def create_run(body: RunRequest):
    return checked(workflow.execute, body.day, body.strategy)


@router.get("/runs")
def runs():
    return workflow.history()


@router.get("/runs/{run_id}")
def run(run_id: str):
    result = workflow.get_run(run_id)
    if not result:
        raise HTTPException(404, "运行记录不存在")
    return result

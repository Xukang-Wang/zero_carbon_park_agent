from typing import Literal, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, constr, model_validator
from backend.services import missions, mission_llm
from backend.services.mission_tools import CATALOG

router = APIRouter(prefix='/api/v1/missions', tags=['AI任务与经营管理'])


class Parameters(BaseModel):
    batch_kw: float = Field(default=400, gt=0, le=5000, allow_inf_nan=False)
    duration_hours: int = Field(default=4, ge=1, le=24)
    release_hour: int = Field(default=0, ge=0, le=23)
    deadline_hour: int = Field(default=24, ge=1, le=24)
    flex_pct: float = Field(default=10, ge=0, le=30, allow_inf_nan=False)
    electrolyzer_kw: float = Field(default=500, gt=0, le=5000, allow_inf_nan=False)
    hydrogen_kwh_kg: float = Field(default=55, ge=40, le=80, allow_inf_nan=False)
    carbon_budget_t: float = Field(default=25, gt=0, le=10000, allow_inf_nan=False)

    @model_validator(mode='after')
    def valid_window(self):
        if self.deadline_hour - self.release_hour < self.duration_hours:
            raise ValueError('交付窗口不足以容纳连续加工时长')
        return self


class MissionRequest(BaseModel):
    kind: Literal['production', 'flexibility', 'hydrogen', 'storage', 'compute_synergy', 'zero_carbon_audit', 'budget']
    brief: constr(strip_whitespace=True, min_length=2, max_length=2000)
    day: Optional[str] = None
    mode: Literal['local', 'llm'] = 'local'
    parameters: Parameters = Field(default_factory=Parameters)


class ReviewRequest(BaseModel):
    decision: Literal['accepted', 'rejected']
    actor: constr(strip_whitespace=True, min_length=1, max_length=80)
    note: constr(strip_whitespace=True, min_length=1, max_length=2000)
    version: int = Field(ge=1)


@router.get('/catalog')
def catalog():
    return {'capabilities': CATALOG, 'model': mission_llm.public_config()}


@router.get('/management')
def management():
    tasks = missions.history()
    counts = {key: sum(t['status'] == key for t in tasks) for key in ('queued', 'running', 'needs_review', 'accepted', 'rejected', 'failed')}
    return {'counts': counts, 'total': len(tasks), 'scope': '最近100项任务；评审通过不代表已执行或已兑现收益',
            'capability_usage': [{'id': c['id'], 'name': c['name'], 'count': sum(t['kind'] == c['id'] for t in tasks)} for c in CATALOG],
            'pending': [t for t in tasks if t['status'] == 'needs_review']}


@router.get('')
def history():
    return [{k: t.get(k) for k in ('id', 'kind', 'brief', 'day', 'mode', 'status', 'created_at', 'model')} for t in missions.history()]


@router.post('', status_code=202)
def create(body: MissionRequest):
    try:
        return missions.submit(body.model_dump())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(422, str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(429, str(exc)) from exc


@router.get('/{task_id}')
def detail(task_id: str):
    task = missions.get(task_id)
    if not task:
        raise HTTPException(404, '任务不存在')
    return task


@router.post('/{task_id}/review')
def review(task_id: str, body: ReviewRequest):
    try:
        return missions.review(task_id, body.decision, body.actor, body.note, body.version)
    except KeyError as exc:
        raise HTTPException(404, '任务不存在') from exc
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from exc

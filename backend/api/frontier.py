"""Frontier Grid-Forming, SOP, Hybrid Multi-Timescale BESS + PINN & Multi-Agent Debate API."""
from __future__ import annotations

import asyncio
import json
import threading
from typing import Literal, Optional
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.services import frontier_lab as lab

router = APIRouter(prefix="/api/v1/frontier", tags=["电网与储能前沿实验室"])


class GFMRequest(BaseModel):
    disturbance_pct: float = Field(default=25.0, ge=5.0, le=50.0, allow_inf_nan=False)
    inertia_h: float = Field(default=6.0, ge=2.0, le=14.0, allow_inf_nan=False)
    damping_d: float = Field(default=18.0, ge=6.0, le=40.0, allow_inf_nan=False)
    scr: float = Field(default=1.8, ge=1.0, le=5.0, allow_inf_nan=False)


class SOPRequest(BaseModel):
    pv_surge_pct: float = Field(default=140.0, ge=50.0, le=220.0, allow_inf_nan=False)
    sop_enabled: bool = True


class HybridBESSRequest(BaseModel):
    day: Optional[str] = None
    fault_mode: Literal["healthy", "micro_short", "cooling_loss"] = "healthy"
    v2g_ev_count: int = Field(default=120, ge=0, le=1000)


class DebateRequest(BaseModel):
    scenario_key: Literal["negative_lmp_overvoltage", "weak_grid_frequency_dip"] = "negative_lmp_overvoltage"
    use_llm: bool = False


@router.get("/overview")
def frontier_overview(day: Optional[str] = None):
    return {
        "gfm": lab.simulate_grid_forming(),
        "sop": lab.simulate_sop_network(),
        "hybrid_bess": lab.simulate_hybrid_bess_and_pinn(day=day),
    }


@router.post("/gfm")
def run_gfm(body: GFMRequest):
    return lab.simulate_grid_forming(body.disturbance_pct, body.inertia_h, body.damping_d, body.scr)


@router.post("/sop")
def run_sop(body: SOPRequest):
    return lab.simulate_sop_network(body.pv_surge_pct, body.sop_enabled)


@router.post("/hybrid-bess")
def run_hybrid_bess(body: HybridBESSRequest):
    return lab.simulate_hybrid_bess_and_pinn(body.day, body.fault_mode, body.v2g_ev_count)


@router.post("/debate/stream")
async def stream_debate(request: Request, body: DebateRequest):
    """Non-blocking async SSE stream of 3-Agent Adversarial Debate + Chief Arbitrator Consensus."""
    loop = asyncio.get_running_loop()
    ev_queue: asyncio.Queue = asyncio.Queue()

    def push(kind, payload):
        loop.call_soon_threadsafe(ev_queue.put_nowait, (kind, payload))

    def runner():
        try:
            for ev_name, payload in lab.stream_agent_debate(body.scenario_key, body.use_llm):
                push(ev_name, payload)
        except Exception as exc:
            push("error", {"detail": str(exc)})
        finally:
            push("eof", None)

    threading.Thread(target=runner, daemon=True).start()

    async def generate():
        deadline = loop.time() + 20.0
        while True:
            if await request.is_disconnected():
                break
            remaining = deadline - loop.time()
            if remaining <= 0:
                break
            try:
                ev_name, payload = await asyncio.wait_for(ev_queue.get(), timeout=min(3.0, remaining))
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
                continue
            if ev_name == "eof":
                break
            yield f"event: {ev_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

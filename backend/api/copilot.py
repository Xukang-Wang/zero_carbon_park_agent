"""Global AI Energy Copilot API (ReAct + Hybrid RAG + MCP-style Tools + Async SSE)."""
from __future__ import annotations

import asyncio
import json
import threading
from typing import Optional
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, constr

from backend.services import copilot, knowledge_rag, mission_llm

router = APIRouter(prefix="/api/v1/copilot", tags=["青屿 AI 能源副驾驶"])


class CopilotRequest(BaseModel):
    query: constr(strip_whitespace=True, min_length=1, max_length=1000)
    day: Optional[str] = None
    use_llm: bool = True


@router.get("/meta")
def copilot_meta():
    return {
        "tools": copilot.TOOL_CATALOG,
        "knowledge_count": len(knowledge_rag.load_cards()),
        "model": mission_llm.public_config(),
        "suggested_prompts": [
            "按 910 号文核验今日是否达到国家级零碳园区标准，并解释等价值与当量值差异",
            "对比 HiGHS LP-MPC 与不确定性鲁棒优化，今天能比启发式多省多少钱？",
            "评估园区 800kW 智算中心通过 Checkpoint 平移、GPU DVFS 降频和液冷余热的算电协同效益",
            "诊断今日园区峰值负荷、储能 BMS 热健康状态与余电制氢潜力",
        ],
    }


@router.get("/knowledge")
def search_knowledge(q: str = "", top_k: int = 4):
    return {"items": knowledge_rag.retrieve(q, top_k=max(1, min(8, top_k)))}


@router.post("/stream")
async def stream_chat(request: Request, body: CopilotRequest):
    """Non-blocking async SSE stream with keep-alive heartbeats and hard 25s timeout."""
    loop = asyncio.get_running_loop()
    ev_queue: asyncio.Queue = asyncio.Queue()

    def push(kind, payload):
        loop.call_soon_threadsafe(ev_queue.put_nowait, (kind, payload))

    def runner():
        try:
            for event_name, payload in copilot.stream_copilot_turn(body.query, day=body.day, use_llm=body.use_llm):
                push(event_name, payload)
        except Exception as exc:
            push("error", {"detail": str(exc)})
        finally:
            push("eof", None)

    threading.Thread(target=runner, daemon=True).start()

    async def generate():
        deadline = loop.time() + 25.0
        while True:
            if await request.is_disconnected():
                break
            remaining = deadline - loop.time()
            if remaining <= 0:
                yield f"event: error\ndata: {json.dumps({'detail': '推演超时（25秒），建议切换「本地引擎」获得毫秒级响应'}, ensure_ascii=False)}\n\n"
                break
            try:
                event_name, payload = await asyncio.wait_for(ev_queue.get(), timeout=min(3.0, remaining))
            except asyncio.TimeoutError:
                yield ": heartbeat\n\n"
                continue
            if event_name == "eof":
                break
            yield f"event: {event_name}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

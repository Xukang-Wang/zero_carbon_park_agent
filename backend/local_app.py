"""CPU-only workbench with optional model calls; no GPU or AI framework required."""
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.api.operations import router
from backend.api.missions import router as missions_router
from backend.api.copilot import router as copilot_router
from backend.api.frontier import router as frontier_router
from backend.api.advanced import router as advanced_router
from backend.services import missions, mission_llm, park_db
from contextlib import asynccontextmanager


@asynccontextmanager
async def lifespan(app):
    park_db.ensure_populated()
    missions.recover()
    try:
        yield
    finally:
        missions.shutdown()

app = FastAPI(title='青屿 ZERO · 本地工作台', version='4.0.0', lifespan=lifespan)
app.include_router(router)
app.include_router(missions_router)
app.include_router(copilot_router)
app.include_router(frontier_router)
app.include_router(advanced_router)


@app.get('/api/v1/health')
def health():
    return {'status': 'healthy', 'mode': 'local', 'specialist_modules': False, 'llm_configured': mission_llm.public_config()['configured']}


@app.get('/api/{path:path}')
def unavailable(path: str):
    raise HTTPException(404, '轻量模式仅提供工作台 API；专业应用请启动完整模式')


DIST = Path(__file__).resolve().parents[1] / 'frontend' / 'dist'
if (DIST / 'assets').is_dir():
    app.mount('/assets', StaticFiles(directory=DIST / 'assets'), name='assets')


@app.get('/{path:path}')
def frontend(path: str):
    if not (DIST / 'index.html').is_file():
        raise HTTPException(503, '请先在 frontend 执行 npm ci 与 npm run build，或使用 Vite 开发服务器')
    return FileResponse(DIST / 'index.html')

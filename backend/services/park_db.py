"""Unified SQLite (WAL) data repository for Qingyu ZERO Carbon Park.

Stores:
- 90-day (2,160h) physically coupled weather, generation, sub-loads, dual-track spot LMP,
  time-varying grid carbon intensity, and industrial water/biogas telemetry.
- Park asset registry & typical scenario day bookmarks.
- Closed-loop action snapshots, shadow-applied operational overrides, audit events, and AgentOps metrics.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / "data" / "qingyu_park.db"

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS weather_hourly (
    timestamp TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    hour INTEGER NOT NULL,
    day_of_week INTEGER NOT NULL,
    is_weekend INTEGER NOT NULL,
    weather_regime TEXT NOT NULL,
    ghi_w_m2 REAL NOT NULL,
    dni_w_m2 REAL NOT NULL,
    cloud_cover REAL NOT NULL,
    ambient_temp_c REAL NOT NULL,
    wind_speed_ms REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_weather_day ON weather_hourly(day);

CREATE TABLE IF NOT EXISTS park_telemetry_hourly (
    timestamp TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    pv_kw REAL NOT NULL,
    wind_kw REAL NOT NULL,
    load_kw REAL NOT NULL,
    mfg_load_kw REAL NOT NULL,
    aidc_load_kw REAL NOT NULL,
    hvac_load_kw REAL NOT NULL,
    water_aux_kw REAL NOT NULL,
    gas_m3 REAL NOT NULL,
    water_m3 REAL NOT NULL,
    reused_water_m3 REAL NOT NULL,
    cod_mg_l REAL NOT NULL,
    nh3_mg_l REAL NOT NULL,
    no3_mg_l REAL NOT NULL,
    biogas_m3 REAL NOT NULL,
    FOREIGN KEY (timestamp) REFERENCES weather_hourly(timestamp)
);
CREATE INDEX IF NOT EXISTS idx_telemetry_day ON park_telemetry_hourly(day);

CREATE TABLE IF NOT EXISTS market_carbon_hourly (
    timestamp TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    tou_price_cny REAL NOT NULL,
    da_lmp_cny REAL NOT NULL,
    rt_lmp_cny REAL NOT NULL,
    grid_ef_kg_kwh REAL NOT NULL,
    carbon_price_cny_t REAL NOT NULL,
    FOREIGN KEY (timestamp) REFERENCES weather_hourly(timestamp)
);
CREATE INDEX IF NOT EXISTS idx_market_day ON market_carbon_hourly(day);

CREATE TABLE IF NOT EXISTS park_assets (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    type TEXT NOT NULL,
    capacity TEXT NOT NULL,
    zone TEXT NOT NULL,
    rated_kw REAL NOT NULL,
    meta_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS scenario_days (
    code TEXT PRIMARY KEY,
    day TEXT NOT NULL,
    label TEXT NOT NULL,
    icon TEXT NOT NULL,
    regime TEXT NOT NULL,
    description TEXT NOT NULL,
    highlight_metric TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS closed_loop_actions (
    id TEXT PRIMARY KEY,
    source_module TEXT NOT NULL,
    title TEXT NOT NULL,
    detail TEXT NOT NULL,
    severity TEXT NOT NULL,
    day TEXT NOT NULL,
    status TEXT NOT NULL,
    owner TEXT NOT NULL,
    snapshot_json TEXT NOT NULL,
    sop_json TEXT NOT NULL,
    events_json TEXT NOT NULL,
    shadow_applied INTEGER NOT NULL DEFAULT 0,
    version INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_cla_status ON closed_loop_actions(status);
CREATE INDEX IF NOT EXISTS idx_cla_shadow ON closed_loop_actions(shadow_applied);

CREATE TABLE IF NOT EXISTS audit_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    actor TEXT NOT NULL,
    module TEXT NOT NULL,
    action TEXT NOT NULL,
    ref_id TEXT NOT NULL,
    payload_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_audit_at ON audit_events(at DESC);

CREATE TABLE IF NOT EXISTS agent_metrics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    source TEXT NOT NULL,
    agent_name TEXT NOT NULL,
    latency_ms REAL NOT NULL,
    guardrail_blocked INTEGER NOT NULL DEFAULT 0,
    reflexion_triggered INTEGER NOT NULL DEFAULT 0,
    tool_count INTEGER NOT NULL DEFAULT 0,
    evidence_grounded INTEGER NOT NULL DEFAULT 1,
    status TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_agent_metrics_at ON agent_metrics(at DESC);
"""


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def connect(db_path: Path | None = None):
    target = db_path or DB_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        conn.execute("PRAGMA foreign_keys=ON;")
        with conn:
            yield conn
    finally:
        conn.close()


def init_schema(db_path: Path | None = None) -> None:
    with connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)


def ensure_populated(db_path: Path | None = None) -> bool:
    """Ensure database exists and has hourly telemetry populated; returns True if initialized."""
    target = db_path or DB_PATH
    init_schema(target)
    with connect(target) as conn:
        cnt = conn.execute("SELECT COUNT(*) FROM park_telemetry_hourly").fetchone()[0]
    if cnt > 0:
        return True
    # Auto-build if missing
    from scripts.build_park_database import build_database
    build_database(db_path=target, write_operations_json=True)
    return True


def list_days(db_path: Path | None = None) -> list[str]:
    ensure_populated(db_path)
    with connect(db_path) as conn:
        return [r[0] for r in conn.execute("SELECT DISTINCT day FROM weather_hourly ORDER BY day ASC").fetchall()]


def list_scenario_days(db_path: Path | None = None) -> list[dict[str, Any]]:
    ensure_populated(db_path)
    with connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM scenario_days ORDER BY day ASC").fetchall()
    return [dict(r) for r in rows]


def fetch_joined_hourly(
    start_day: str | None = None,
    end_day: str | None = None,
    limit_days: int | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Fetch joined weather + telemetry + market + carbon hourly series."""
    ensure_populated(db_path)
    with connect(db_path) as conn:
        if start_day and end_day:
            sql = """
                SELECT w.*, t.pv_kw, t.wind_kw, t.load_kw, t.mfg_load_kw, t.aidc_load_kw,
                       t.hvac_load_kw, t.water_aux_kw, t.gas_m3, t.water_m3, t.reused_water_m3,
                       t.cod_mg_l, t.nh3_mg_l, t.no3_mg_l, t.biogas_m3,
                       m.tou_price_cny, m.da_lmp_cny, m.rt_lmp_cny, m.grid_ef_kg_kwh, m.carbon_price_cny_t
                FROM weather_hourly w
                JOIN park_telemetry_hourly t ON w.timestamp = t.timestamp
                JOIN market_carbon_hourly m ON w.timestamp = m.timestamp
                WHERE w.day >= ? AND w.day <= ?
                ORDER BY w.timestamp ASC
            """
            rows = conn.execute(sql, (start_day, end_day)).fetchall()
        elif end_day and limit_days:
            day_rows = conn.execute(
                "SELECT DISTINCT day FROM weather_hourly WHERE day <= ? ORDER BY day DESC LIMIT ?",
                (end_day, int(limit_days)),
            ).fetchall()
            if not day_rows:
                return []
            min_day = day_rows[-1][0]
            sql = """
                SELECT w.*, t.pv_kw, t.wind_kw, t.load_kw, t.mfg_load_kw, t.aidc_load_kw,
                       t.hvac_load_kw, t.water_aux_kw, t.gas_m3, t.water_m3, t.reused_water_m3,
                       t.cod_mg_l, t.nh3_mg_l, t.no3_mg_l, t.biogas_m3,
                       m.tou_price_cny, m.da_lmp_cny, m.rt_lmp_cny, m.grid_ef_kg_kwh, m.carbon_price_cny_t
                FROM weather_hourly w
                JOIN park_telemetry_hourly t ON w.timestamp = t.timestamp
                JOIN market_carbon_hourly m ON w.timestamp = m.timestamp
                WHERE w.day >= ? AND w.day <= ?
                ORDER BY w.timestamp ASC
            """
            rows = conn.execute(sql, (min_day, end_day)).fetchall()
        else:
            sql = """
                SELECT w.*, t.pv_kw, t.wind_kw, t.load_kw, t.mfg_load_kw, t.aidc_load_kw,
                       t.hvac_load_kw, t.water_aux_kw, t.gas_m3, t.water_m3, t.reused_water_m3,
                       t.cod_mg_l, t.nh3_mg_l, t.no3_mg_l, t.biogas_m3,
                       m.tou_price_cny, m.da_lmp_cny, m.rt_lmp_cny, m.grid_ef_kg_kwh, m.carbon_price_cny_t
                FROM weather_hourly w
                JOIN park_telemetry_hourly t ON w.timestamp = t.timestamp
                JOIN market_carbon_hourly m ON w.timestamp = m.timestamp
                ORDER BY w.timestamp ASC
            """
            rows = conn.execute(sql).fetchall()
    return [dict(r) for r in rows]


def fetch_day_weather_summary(day: str, db_path: Path | None = None) -> dict[str, Any]:
    rows = fetch_joined_hourly(start_day=day, end_day=day, db_path=db_path)
    if not rows:
        return {"day": day, "regime": "sunny", "max_ghi": 0.0, "max_temp_c": 25.0, "avg_wind_ms": 5.0, "min_lmp": 0.32}
    regimes = [r["weather_regime"] for r in rows]
    dominant = max(set(regimes), key=regimes.count)
    return {
        "day": day,
        "regime": dominant,
        "max_ghi": round(max(r["ghi_w_m2"] for r in rows), 1),
        "max_temp_c": round(max(r["ambient_temp_c"] for r in rows), 1),
        "min_temp_c": round(min(r["ambient_temp_c"] for r in rows), 1),
        "avg_wind_ms": round(sum(r["wind_speed_ms"] for r in rows) / len(rows), 2),
        "avg_cloud_cover": round(sum(r["cloud_cover"] for r in rows) / len(rows), 2),
        "min_da_lmp": round(min(r["da_lmp_cny"] for r in rows), 3),
        "max_da_lmp": round(max(r["da_lmp_cny"] for r in rows), 3),
        "negative_lmp_hours": sum(1 for r in rows if r["da_lmp_cny"] < 0 or r["rt_lmp_cny"] < 0),
        "avg_grid_ef": round(sum(r["grid_ef_kg_kwh"] for r in rows) / len(rows), 3),
    }


def database_stats(db_path: Path | None = None) -> dict[str, Any]:
    ensure_populated(db_path)
    target = db_path or DB_PATH
    with connect(target) as conn:
        hours = conn.execute("SELECT COUNT(*) FROM park_telemetry_hourly").fetchone()[0]
        days = conn.execute("SELECT COUNT(DISTINCT day) FROM weather_hourly").fetchone()[0]
        date_span = conn.execute("SELECT MIN(day), MAX(day) FROM weather_hourly").fetchone()
        assets = conn.execute("SELECT COUNT(*) FROM park_assets").fetchone()[0]
        actions = conn.execute("SELECT COUNT(*) FROM closed_loop_actions").fetchone()[0]
        audits = conn.execute("SELECT COUNT(*) FROM audit_events").fetchone()[0]
        metrics = conn.execute("SELECT COUNT(*) FROM agent_metrics").fetchone()[0]
        scenarios = [dict(r) for r in conn.execute("SELECT * FROM scenario_days ORDER BY day ASC").fetchall()]
        regimes = {
            r[0]: r[1]
            for r in conn.execute(
                "SELECT weather_regime, COUNT(DISTINCT day) FROM weather_hourly GROUP BY weather_regime"
            ).fetchall()
        }
    return {
        "db_file": str(target.name),
        "size_kb": round(target.stat().st_size / 1024.0, 1) if target.exists() else 0.0,
        "journal_mode": "WAL",
        "total_hours": hours,
        "total_days": days,
        "start_day": date_span[0],
        "end_day": date_span[1],
        "assets_count": assets,
        "closed_loop_actions": actions,
        "audit_events": audits,
        "agent_metrics": metrics,
        "regime_days": regimes,
        "scenario_days": scenarios,
    }


def record_audit(actor: str, module: str, action: str, ref_id: str, payload: dict[str, Any], db_path: Path | None = None) -> None:
    init_schema(db_path)
    with connect(db_path) as conn:
        conn.execute(
            "INSERT INTO audit_events (at, actor, module, action, ref_id, payload_json) VALUES (?, ?, ?, ?, ?, ?)",
            (utc_now(), actor, module, action, ref_id, json.dumps(payload, ensure_ascii=False)),
        )


def record_agent_metric(
    source: str,
    agent_name: str,
    latency_ms: float,
    guardrail_blocked: bool = False,
    reflexion_triggered: bool = False,
    tool_count: int = 0,
    evidence_grounded: bool = True,
    status: str = "completed",
    db_path: Path | None = None,
) -> None:
    init_schema(db_path)
    with connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_metrics
            (at, source, agent_name, latency_ms, guardrail_blocked, reflexion_triggered, tool_count, evidence_grounded, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                utc_now(),
                source,
                agent_name,
                round(float(latency_ms), 2),
                1 if guardrail_blocked else 0,
                1 if reflexion_triggered else 0,
                int(tool_count),
                1 if evidence_grounded else 0,
                status,
            ),
        )

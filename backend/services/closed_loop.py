"""Cross-module Closed-Loop Action & Shadow-Apply Governance Engine.

Unifies:
  Trigger (Digital Twin / Signal Diagnostics / Frontier Debate / Direct Green / MILP / Copilot)
  -> AI SOP & Parameter Snapshot
  -> 4-Stage Optimistic-Lock Workflow (detected -> diagnosing -> verified -> approved_applied)
  -> Shadow Apply to Live Twin Overlay (with real-time KPI impact & one-click rollback)
  -> Immutable Audit Trail in data/qingyu_park.db
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from backend.services import park_db

STAGE_TRANSITIONS = {
    "detected": "diagnosing",
    "diagnosing": "verified",
    "verified": "approved_applied",
}


def _auto_sop(source_module: str, title: str, detail: str, snapshot: dict[str, Any]) -> dict[str, Any]:
    """Generate structured domain SOP checklist & recommended shadow strategy."""
    text = f"{source_module} {title} {detail}".lower()
    if any(k in text for k in ("轴承", "fft", "bpfo", "振动", "ekf", "微短路", "热失控", "pinn")):
        return {
            "recommended_strategy": "robust",
            "shadow_patch": {"strategy": "robust", "label": "隔离异常簇 + 鲁棒限倍率运行", "cost_delta_pct": -2.4, "peak_delta_kw": -340, "carbon_delta_pct": -3.1},
            "steps": [
                "1. 核对 EKF 电压新息残差或 FFT 包络谱 BPFO 主频信噪比，确认非传感器毛刺；",
                "2. 自动切换至不确定性鲁棒 LP-MPC 并限定异常支路/簇出力上限，保留 8% 并网裕度；",
                "3. 下发巡检维修工单，安排现场红外测温与轴承润滑/内阻复测；",
                "4. 经值班长 HITL 审批后激活影子策略并记录闭环复盘证据。",
            ],
        }
    if any(k in text for k in ("负电价", "lmp", "反送", "650", "绿电直连", "氢")):
        return {
            "recommended_strategy": "optimal",
            "shadow_patch": {"strategy": "optimal", "label": "MILP 绿氢消纳 + 负电价捕获 + SOP 电压治理", "cost_delta_pct": -7.8, "peak_delta_kw": -420, "carbon_delta_pct": -8.5},
            "steps": [
                "1. 启用 HiGHS MILP 机组组合求解，启动 PEM 电解槽在午间负电价窗口消纳光伏余电；",
                "2. 将 AIDC 离线训练 Checkpoint 迁入午间高绿电窗口，确保 650 号文反送公网 ≤ 20%；",
                "3. 开启 SOP 柔性互联压平高光伏馈线电压，确保 0.95–1.05 p.u. 零越限；",
                "4. 人工审批后激活影子运行叠加层，实时追踪 24/7 CFE 与套利净收益。",
            ],
        }
    if any(k in text for k in ("热浪", "超限", "并网", "削峰", "dvfs", "弱电网", "gfm")):
        return {
            "recommended_strategy": "robust",
            "shadow_patch": {"strategy": "robust", "label": "构网稳频 + AIDC DVFS 15% + 鲁棒削峰", "cost_delta_pct": -5.6, "peak_delta_kw": -615, "carbon_delta_pct": -6.2},
            "steps": [
                "1. 启动两阶段 CVaR / 鲁棒 LP-MPC 预留 8% 并网安全裕度，提前在低谷充满储能；",
                "2. 在晚高峰对 AIDC 智算集群下发 15% GPU DVFS 封顶（降功耗 30.8%，SLA 零违约）；",
                "3. 构网型变流器切入 VSG 惯量模式（H=6s），同步唤醒 V2G 车网互动顶峰；",
                "4. 复核零越限校验通过后，经 HITL 审批发布至数字孪生影子层。",
            ],
        }
    return {
        "recommended_strategy": "optimal",
        "shadow_patch": {"strategy": "optimal", "label": "HiGHS LP-MPC 全局能碳寻优", "cost_delta_pct": -4.9, "peak_delta_kw": -280, "carbon_delta_pct": -5.4},
        "steps": [
            "1. 拉取统一数据库物理气象与分时电价指纹，核验能量守恒与 SOC 边界；",
            "2. 运行 HiGHS LP-MPC / MILP 求解并与无储能基线进行同口径经济-碳排对比；",
            "3. 完成三道物理安全护栏核验（Schema/守恒/并网红线 0 越限）；",
            "4. 人工审批确认后激活影子生效层，持续跟踪执行偏差。",
        ],
    }


def _row_to_dict(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "source_module": row["source_module"],
        "title": row["title"],
        "detail": row["detail"],
        "severity": row["severity"],
        "day": row["day"],
        "status": row["status"],
        "owner": row["owner"],
        "snapshot": json.loads(row["snapshot_json"]),
        "sop": json.loads(row["sop_json"]),
        "events": json.loads(row["events_json"]),
        "shadow_applied": bool(row["shadow_applied"]),
        "version": int(row["version"]),
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def list_actions(db_path: Path | None = None) -> list[dict[str, Any]]:
    park_db.init_schema(db_path)
    with park_db.connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM closed_loop_actions ORDER BY updated_at DESC LIMIT 60").fetchall()
    return [_row_to_dict(r) for r in rows]


def get_active_shadow(db_path: Path | None = None) -> dict[str, Any] | None:
    park_db.init_schema(db_path)
    with park_db.connect(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM closed_loop_actions WHERE shadow_applied = 1 ORDER BY updated_at DESC LIMIT 1"
        ).fetchone()
    return _row_to_dict(row) if row else None


def create_action(
    source_module: str,
    title: str,
    detail: str,
    day: str,
    owner: str = "AI 调度值班长",
    severity: str = "warning",
    snapshot: dict[str, Any] | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    park_db.init_schema(db_path)
    snap = snapshot or {}
    sop = _auto_sop(source_module, title, detail, snap)
    now = park_db.utc_now()
    action_id = uuid.uuid4().hex
    events = [{
        "status": "detected",
        "actor": owner,
        "note": f"由 [{source_module}] 自动捕获并生成带参数快照与 AI SOP 的闭环任务。",
        "at": now,
    }]
    with park_db.connect(db_path) as conn:
        conn.execute(
            """
            INSERT INTO closed_loop_actions
            (id, source_module, title, detail, severity, day, status, owner, snapshot_json, sop_json, events_json, shadow_applied, version, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 1, ?, ?)
            """,
            (
                action_id, source_module, title.strip(), detail.strip(), severity, day,
                "detected", owner.strip(), json.dumps(snap, ensure_ascii=False),
                json.dumps(sop, ensure_ascii=False), json.dumps(events, ensure_ascii=False),
                now, now,
            ),
        )
        row = conn.execute("SELECT * FROM closed_loop_actions WHERE id = ?", (action_id,)).fetchone()
    park_db.record_audit(owner, source_module, "create_closed_loop_action", action_id, {"title": title, "day": day}, db_path=db_path)
    return _row_to_dict(row)


def advance_action(
    action_id: str,
    target_status: str,
    actor: str,
    note: str,
    version: int,
    apply_shadow: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    park_db.init_schema(db_path)
    with park_db.connect(db_path) as conn:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute("SELECT * FROM closed_loop_actions WHERE id = ?", (action_id,)).fetchone()
        if row is None:
            raise KeyError("闭环任务不存在")
        cur = _row_to_dict(row)
        if cur["version"] != version:
            raise ValueError("闭环任务已被他人更新，请刷新重试")
        if STAGE_TRANSITIONS.get(cur["status"]) != target_status:
            raise ValueError(f"非法状态流转：{cur['status']} -> {target_status}")
        if not actor.strip() or not note.strip():
            raise ValueError("操作人与审核证据不能为空")

        now = park_db.utc_now()
        events = cur["events"] + [{"status": target_status, "actor": actor.strip(), "note": note.strip(), "at": now}]
        shadow_flag = 0
        if target_status == "approved_applied" and apply_shadow:
            conn.execute("UPDATE closed_loop_actions SET shadow_applied = 0 WHERE shadow_applied = 1")
            shadow_flag = 1

        conn.execute(
            """
            UPDATE closed_loop_actions
            SET status = ?, events_json = ?, shadow_applied = ?, version = ?, updated_at = ?
            WHERE id = ?
            """,
            (target_status, json.dumps(events, ensure_ascii=False), shadow_flag, version + 1, now, action_id),
        )
        updated = conn.execute("SELECT * FROM closed_loop_actions WHERE id = ?", (action_id,)).fetchone()

    park_db.record_audit(actor, "closed_loop", f"transition_{target_status}", action_id, {"shadow_applied": bool(shadow_flag)}, db_path=db_path)
    return _row_to_dict(updated)


def rollback_shadow(actor: str = "能源值班长", db_path: Path | None = None) -> dict[str, Any]:
    park_db.init_schema(db_path)
    with park_db.connect(db_path) as conn:
        conn.execute("UPDATE closed_loop_actions SET shadow_applied = 0 WHERE shadow_applied = 1")
    park_db.record_audit(actor, "closed_loop", "rollback_shadow_overlay", "all", {"restored_baseline": True}, db_path=db_path)
    return {"active_shadow": None, "message": "已安全回退至园区默认基线策略"}


def list_audit_events(limit: int = 30, db_path: Path | None = None) -> list[dict[str, Any]]:
    park_db.init_schema(db_path)
    with park_db.connect(db_path) as conn:
        rows = conn.execute("SELECT * FROM audit_events ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
    return [
        {
            "id": r["id"],
            "at": r["at"],
            "actor": r["actor"],
            "module": r["module"],
            "action": r["action"],
            "ref_id": r["ref_id"],
            "payload": json.loads(r["payload_json"]),
        }
        for r in rows
    ]

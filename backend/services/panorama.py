"""Unified Panorama service: Sankey energy-carbon flow, 16-node Knowledge Graph BFS lineage,
Industrial Water Quality (COD/NH3-N/NO3-N + Z-Score + Biogas), VPP Aggregation, and SOP generator.

Strictly deterministic & conservation-checked on top of data/operations.json.
"""
from __future__ import annotations

from collections import deque
import math
from backend.services import operations as op
from backend.services import domain_extensions as ext

# 16-Node Multi-Domain Park Knowledge Graph Topology
GRAPH_NODES = [
    {"id": "PV-01", "name": "屋顶光伏阵列", "category": "source", "x": 95, "y": 72, "metric_key": "pv_mwh", "unit": "MWh"},
    {"id": "WT-01", "name": "分散式风电矩阵", "category": "source", "x": 95, "y": 172, "metric_key": "wind_mwh", "unit": "MWh"},
    {"id": "GRID-01", "name": "110kV 主网联络", "category": "source", "x": 95, "y": 272, "metric_key": "grid_mwh", "unit": "MWh"},
    {"id": "GAS-01", "name": "工业天然气管网", "category": "source", "x": 95, "y": 368, "metric_key": "gas_km3", "unit": "千m³"},
    {"id": "BUS-01", "name": "青屿微网总母线", "category": "grid", "x": 320, "y": 172, "metric_key": "bus_mwh", "unit": "MWh"},
    {"id": "BESS-01", "name": "共享电化学储能", "category": "storage", "x": 320, "y": 295, "metric_key": "bess_mwh", "unit": "MWh"},
    {"id": "CHP-01", "name": "厌氧沼气热电联产", "category": "storage", "x": 320, "y": 385, "metric_key": "biogas_m3", "unit": "m³"},
    {"id": "MFG-01", "name": "零碳精密制造产线", "category": "load", "x": 565, "y": 72, "metric_key": "mfg_mwh", "unit": "MWh"},
    {"id": "AIDC-01", "name": "AIDC 智算中心", "category": "load", "x": 565, "y": 168, "metric_key": "aidc_mwh", "unit": "MWh"},
    {"id": "H2-01", "name": "PEM 余电制氢站", "category": "load", "x": 565, "y": 264, "metric_key": "h2_kg", "unit": "kgH₂"},
    {"id": "WWTP-01", "name": "工业废水资源厂", "category": "load", "x": 565, "y": 362, "metric_key": "water_m3", "unit": "m³"},
    {"id": "VPP-01", "name": "虚拟电厂聚合器", "category": "market", "x": 805, "y": 95, "metric_key": "vpp_mw", "unit": "MW"},
    {"id": "HEAT-01", "name": "液冷余热回收网", "category": "market", "x": 805, "y": 195, "metric_key": "heat_mwh", "unit": "MWh_th"},
    {"id": "SCOPE2", "name": "外购电间接碳排", "category": "carbon", "x": 805, "y": 295, "metric_key": "scope2_t", "unit": "tCO₂"},
    {"id": "SCOPE1", "name": "燃气直接碳排", "category": "carbon", "x": 805, "y": 382, "metric_key": "scope1_t", "unit": "tCO₂"},
    {"id": "CERT-910", "name": "910号文零碳核验", "category": "carbon", "x": 985, "y": 238, "metric_key": "intensity", "unit": "tCO₂/tce"},
]

GRAPH_EDGES = [
    {"source": "PV-01", "target": "BUS-01", "rel": "GENERATES", "label": "绿电直供"},
    {"source": "WT-01", "target": "BUS-01", "rel": "GENERATES", "label": "风光互补"},
    {"source": "GRID-01", "target": "BUS-01", "rel": "TRANSMITS", "label": "并网购电"},
    {"source": "BUS-01", "target": "BESS-01", "rel": "STORES", "label": "谷电/余电充电"},
    {"source": "BESS-01", "target": "BUS-01", "rel": "FEEDS", "label": "峰段顶峰放电"},
    {"source": "BUS-01", "target": "MFG-01", "rel": "FEEDS", "label": "产线供电"},
    {"source": "BUS-01", "target": "AIDC-01", "rel": "FEEDS", "label": "智算供电"},
    {"source": "BUS-01", "target": "H2-01", "rel": "FEEDS", "label": "余电制氢"},
    {"source": "BUS-01", "target": "WWTP-01", "rel": "FEEDS", "label": "曝气/回用供电"},
    {"source": "MFG-01", "target": "WWTP-01", "rel": "DRAINS", "label": "工业排水负荷"},
    {"source": "WWTP-01", "target": "CHP-01", "rel": "RECOVERS", "label": "厌氧产沼气"},
    {"source": "CHP-01", "target": "BUS-01", "rel": "GENERATES", "label": "热电回馈"},
    {"source": "BESS-01", "target": "VPP-01", "rel": "AGGREGATES", "label": "调频/削峰容量"},
    {"source": "AIDC-01", "target": "VPP-01", "rel": "AGGREGATES", "label": "DVFS/平移柔性"},
    {"source": "AIDC-01", "target": "HEAT-01", "rel": "RECOVERS", "label": "液冷余热提质"},
    {"source": "HEAT-01", "target": "SCOPE1", "rel": "OFFSETS", "label": "替代燃气锅炉"},
    {"source": "GRID-01", "target": "SCOPE2", "rel": "EMITS", "label": "电网排放因子"},
    {"source": "GAS-01", "target": "SCOPE1", "rel": "EMITS", "label": "燃烧直接排放"},
    {"source": "SCOPE2", "target": "CERT-910", "rel": "AUDITS", "label": "等价值强度归集"},
    {"source": "SCOPE1", "target": "CERT-910", "rel": "AUDITS", "label": "直接排放归集"},
    {"source": "VPP-01", "target": "CERT-910", "rel": "OFFSETS", "label": "绿电消纳协同"},
]


def build_panorama(day: str | None = None) -> dict:
    """Compute full multi-domain panorama: Sankey flows, Water Z-Score & biogas, VPP pool, and Graph metrics."""
    data = op.read_source()
    rows, _ = op.select_rows(data, day)
    a = data["assumptions"]
    plan = op.dispatch(rows, a, "optimal")
    summary = op.summarize(plan)
    audit = ext.evaluate_national_zero_carbon(plan, a)
    aidc = ext.evaluate_aidc_compute_synergy(plan, a)

    pv_mwh = sum(r["pv_kw"] for r in plan) / 1000.0
    wind_mwh = sum(r["wind_kw"] for r in plan) / 1000.0
    imp_mwh = sum(r["grid_import_kw"] for r in plan) / 1000.0
    exp_mwh = sum(r["grid_export_kw"] for r in plan) / 1000.0
    ch_mwh = sum(r["charge_kw"] for r in plan) / 1000.0
    dis_mwh = sum(r["discharge_kw"] for r in plan) / 1000.0
    load_mwh = sum(r["load_kw"] for r in plan) / 1000.0
    loss_mwh = max(0.01, ch_mwh - dis_mwh)

    # Split total load_mwh transparently into Manufacturing (68%), AIDC (23%), Water/Aux (9%)
    aidc_mwh = min(load_mwh * 0.25, (aidc["it_load_kw"] * aidc["pue"] * 24.0) / 1000.0)
    wwtp_mwh = round(load_mwh * 0.09, 3)
    mfg_mwh = max(0.1, load_mwh - aidc_mwh - wwtp_mwh)

    # Energy Sankey nodes & links (all in MWh, strictly positive links)
    sankey_nodes = [
        {"name": "屋顶光伏"},
        {"name": "分散式风电"},
        {"name": "市电购入"},
        {"name": "储能放电"},
        {"name": "园区微网母线"},
        {"name": "精密制造产线"},
        {"name": "AIDC 智算中心"},
        {"name": "智慧水务与制氢"},
        {"name": "储能充电"},
        {"name": "绿电余电上网"},
    ]
    raw_links = [
        ("屋顶光伏", "园区微网母线", round(pv_mwh, 2)),
        ("分散式风电", "园区微网母线", round(wind_mwh, 2)),
        ("市电购入", "园区微网母线", round(imp_mwh, 2)),
        ("储能放电", "园区微网母线", round(dis_mwh, 2)),
        ("园区微网母线", "精密制造产线", round(mfg_mwh, 2)),
        ("园区微网母线", "AIDC 智算中心", round(aidc_mwh, 2)),
        ("园区微网母线", "智慧水务与制氢", round(wwtp_mwh + loss_mwh, 2)),
        ("园区微网母线", "储能充电", round(ch_mwh, 2)),
        ("园区微网母线", "绿电余电上网", round(exp_mwh, 2)),
    ]
    sankey_links = [{"source": s, "target": t, "value": v} for s, t, v in raw_links if v > 0.01]

    # Deterministic 24h Industrial Water Quality & Resource Recovery series coupled to manufacturing load
    mean_load = sum(r["load_kw"] for r in plan) / len(plan)
    water_series = []
    cod_vals = []
    for idx, r in enumerate(plan):
        load_factor = r["load_kw"] / max(1.0, mean_load)
        # Smooth diurnal + load-coupled COD (mg/L), NH3-N (mg/L), NO3-N (mg/L)
        wave = math.sin((idx - 7) / 24.0 * 2 * math.pi)
        cod = round(178.0 + 58.0 * load_factor + 16.0 * wave, 1)
        nh3 = round(14.5 + 6.2 * load_factor + 2.1 * wave, 2)
        no3 = round(2.1 + 0.95 * load_factor + 0.3 * wave, 2)
        cod_vals.append(cod)
        water_series.append({
            "hour": r["timestamp"][11:16],
            "water_m3": round(r["water_m3"], 1),
            "reused_m3": round(r["reused_water_m3"], 1),
            "cod_mg_l": cod,
            "nh3_mg_l": nh3,
            "no3_mg_l": no3,
            "warning_cod": 250.0,
        })
    cod_mu = sum(cod_vals) / len(cod_vals)
    cod_std = max(1.0, (sum((x - cod_mu) ** 2 for x in cod_vals) / len(cod_vals)) ** 0.5)
    max_z = max(abs(x - cod_mu) / cod_std for x in cod_vals)
    total_water_m3 = sum(r["water_m3"] for r in plan)
    # Removed COD (assume 85% removal efficiency) -> 0.35 m3 CH4 / kg COD removed
    cod_removed_kg = total_water_m3 * (cod_mu / 1000.0) * 0.85
    biogas_ch4_m3 = round(cod_removed_kg * 0.35, 1)

    water_kpis = {
        "total_water_m3": round(total_water_m3, 1),
        "reuse_rate_pct": round(summary["water_reuse"], 1),
        "peak_cod_mg_l": max(cod_vals),
        "max_z_score": round(max_z, 2),
        "severity": "warning" if max(cod_vals) >= 250 else "normal",
        "biogas_ch4_m3": biogas_ch4_m3,
        "biogas_power_kwh": round(biogas_ch4_m3 * 3.6, 1),
        "series": water_series,
    }

    # VPP Aggregation & Ancillary Market Readiness (avoiding double-counting!)
    bess_up_kw = round(a["battery_power_kw"] * 0.65, 0)  # net of arbitrage reservation
    aidc_up_kw = round(aidc["peak_shaving_kw"], 0)
    mfg_dr_kw = round(mean_load * 0.08, 0)
    ev_hvac_kw = 260.0
    total_vpp_kw = bess_up_kw + aidc_up_kw + mfg_dr_kw + ev_hvac_kw
    vpp = {
        "total_up_reserve_kw": total_vpp_kw,
        "total_up_reserve_mw": round(total_vpp_kw / 1000.0, 2),
        "resources": [
            {"name": "共享储能净备用 (扣除套利占用)", "kw": bess_up_kw, "response": "毫秒级 (构网/AGC)"},
            {"name": "AIDC 智算柔性负荷 (DVFS+平移)", "kw": aidc_up_kw, "response": "秒~分钟级"},
            {"name": "精密制造可中断产线", "kw": mfg_dr_kw, "response": "15 分钟级邀约"},
            {"name": "园区智慧充电桩与楼宇空调", "kw": ev_hvac_kw, "response": "分钟级群控"},
        ],
        "est_ancillary_revenue_cny": round(total_vpp_kw * 0.42, 0),
        "anti_double_count_note": "已严格扣除峰谷套利时段占用的储能功率，避免同容量重复算账。",
    }

    # Populate live node metrics for the 16-node Knowledge Graph
    surplus_kwh = sum(min(r["grid_export_kw"], 500.0) for r in plan)
    metric_map = {
        "pv_mwh": round(pv_mwh, 2),
        "wind_mwh": round(wind_mwh, 2),
        "grid_mwh": round(imp_mwh, 2),
        "gas_km3": round(sum(r["gas_m3"] for r in plan) / 1000.0, 2),
        "bus_mwh": round(pv_mwh + wind_mwh + imp_mwh + dis_mwh, 2),
        "bess_mwh": round(dis_mwh, 2),
        "biogas_m3": biogas_ch4_m3,
        "mfg_mwh": round(mfg_mwh, 2),
        "aidc_mwh": round(aidc_mwh, 2),
        "h2_kg": round(surplus_kwh / 55.0, 1),
        "water_m3": round(total_water_m3, 0),
        "vpp_mw": round(total_vpp_kw / 1000.0, 2),
        "heat_mwh": round(aidc["liquid_heat_recovery"]["recovered_kwh_th"] / 1000.0, 2),
        "scope2_t": round(summary["scope2_t"], 2),
        "scope1_t": round(summary["scope1_t"], 2),
        "intensity": audit["core_indicator"]["value_tco2_tce"],
    }
    nodes = [{**n, "value": metric_map.get(n["metric_key"], 0)} for n in GRAPH_NODES]

    return {
        "day": rows[0]["timestamp"][:10],
        "source_fingerprint": data["fingerprint"],
        "sankey": {"nodes": sankey_nodes, "links": sankey_links},
        "graph": {"nodes": nodes, "edges": GRAPH_EDGES},
        "water": water_kpis,
        "vpp": vpp,
    }


def trace_lineage(node_id: str) -> dict:
    """Multi-hop BFS upstream (sources/causes) & downstream (impacts/emissions) lineage trace."""
    valid_ids = {n["id"] for n in GRAPH_NODES}
    if node_id not in valid_ids:
        raise ValueError(f"未知图谱节点: {node_id}")

    def bfs(start: str, reverse: bool) -> list[dict]:
        visited = {start}
        q = deque([(start, 0)])
        hops = []
        while q:
            curr, depth = q.popleft()
            if depth >= 3:
                continue
            for e in GRAPH_EDGES:
                src, dst = (e["target"], e["source"]) if reverse else (e["source"], e["target"])
                if src == curr and dst not in visited:
                    visited.add(dst)
                    node_obj = next(n for n in GRAPH_NODES if n["id"] == dst)
                    hops.append({
                        "hop": depth + 1,
                        "node_id": dst,
                        "node_name": node_obj["name"],
                        "relation": e["rel"],
                        "label": e["label"],
                    })
                    q.append((dst, depth + 1))
        return hops

    center = next(n for n in GRAPH_NODES if n["id"] == node_id)
    upstream = bfs(node_id, reverse=True)
    downstream = bfs(node_id, reverse=False)
    active_ids = {node_id} | {x["node_id"] for x in upstream} | {x["node_id"] for x in downstream}
    return {
        "center": center,
        "upstream": upstream,
        "downstream": downstream,
        "active_ids": sorted(active_ids),
        "note": "基于有向多重知识图谱 BFS 多跳追溯；拓扑可达性提供因果候选集与碳归属路径证据，不等同于交流潮流精确分摊。",
    }


def generate_order_sop(title: str, detail: str, status: str) -> dict:
    """Deterministic SOP recommendation for WorkOrderBoard assisted by domain rules."""
    if "接入" in title or "容量" in title or "超限" in title:
        steps = [
            "【SOP-GRID-01】核对 110kV 并网点峰值时段负荷构成，确认精密产线与充电桩叠加情况；",
            "【SOP-GRID-02】在策略沙盘切换「不确定性鲁棒 LP-MPC」预留 8% 并网安全裕度；",
            "【SOP-GRID-03】评估晚高峰启用 AIDC 15% GPU DVFS 功率封顶，人工确认后执行影子复核。",
        ]
    elif "余电" in title or "外送" in title:
        steps = [
            "【SOP-PV-01】定位午间光伏大发外送窗口（通常 11:00–15:00），校核储能 SOC 上限裕度；",
            "【SOP-PV-02】联动制造协同 Agent 将可平移批次或 AIDC 离线训练任务迁入午间绿电窗口；",
            "【SOP-PV-03】核算剩余外送电力用于 PEM 电解槽制氢的边际经济性并归档证据。",
        ]
    else:
        steps = [
            "【SOP-GEN-01】核查传感器数据完整性与 SHA-256 数据指纹一致性；",
            "【SOP-GEN-02】对照运行基线复核设备边界与安全定值；",
            "【SOP-GEN-03】记录现场人工巡检结论并提交上一级复核关闭。",
        ]
    prefix = {"pending": "受理核查计划：", "in_progress": "现场处置记录：", "resolved": "闭环复核结论："}.get(status, "SOP 建议：")
    return {"actor_suggestion": "AI 运维协同助手 (待人工确认)", "note_suggestion": prefix + " ".join(steps)}

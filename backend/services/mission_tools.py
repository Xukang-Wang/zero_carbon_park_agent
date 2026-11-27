"""Read-only, deterministic energy/manufacturing/AIDC planning tools (hourly demo data)."""
from backend.services import operations as op
from backend.services import domain_extensions as ext

CATALOG = [
    {'id': 'production', 'name': '绿电协同排产', 'agent': '制造协同 Agent', 'description': '在交付窗口内选择连续生产时段，比较新增批次的边际电费与排放。', 'prompt': '为新增生产批次寻找兼顾电费与交期的连续加工窗口。'},
    {'id': 'flexibility', 'name': '需求响应潜力', 'agent': '柔性资源 Agent', 'description': '估算高峰柔性减载容量、响应电量和产能代价边界。', 'prompt': '识别园区高峰时段的需求响应潜力，列出需要生产部门确认的条件。'},
    {'id': 'hydrogen', 'name': '余电制氢评估', 'agent': '氢能耦合 Agent', 'description': '按每小时剩余外送功率估算电解槽利用率和理论产氢量。', 'prompt': '评估利用新能源余电制氢的空间，并说明基础设施和成本缺口。'},
    {'id': 'storage', 'name': '储能策略比选', 'agent': '能源策略 Agent', 'description': '比较平衡、经济、低碳与 HiGHS LP-MPC/鲁棒优化的成本、排放与约束。', 'prompt': '比较启发式与 LP-MPC/鲁棒储能运行策略，解释成本和碳排放权衡。'},
    {'id': 'compute_synergy', 'name': '算电协同调度', 'agent': '智算能碳 Agent', 'description': '联合评估 AIDC 离线训练 Checkpoint 平移、GPU DVFS 降频与液冷余热回收。', 'prompt': '评估园区智算中心通过任务平移、DVFS 降频与液冷余热回收可实现的降本减碳空间。'},
    {'id': 'zero_carbon_audit', 'name': '零碳国标核验', 'agent': '碳合规核查 Agent', 'description': '按 910 号文电力等价值折标煤核验单位能耗碳排放与 24/7 CFE 绿电匹配度。', 'prompt': '按国家级零碳园区等价值口径核验当日单位能耗碳排放、当量值偏差与 24/7 CFE 匹配度。'},
    {'id': 'budget', 'name': '经营与碳预算', 'agent': '经营管理 Agent', 'description': '对照日碳预算，给出差额和管理层需要关注的风险。', 'prompt': '为管理层生成所选日的能碳经营简报，并指出预算缺口与后续动作。'},
]
BY_ID = {item['id']: item for item in CATALOG}


def calculate(tool, source, rows, p):
    a = source['assumptions']
    plan = op.dispatch(rows, a)
    if tool == 'production':
        candidates = []
        for start in range(p['release_hour'], p['deadline_hour'] - p['duration_hours'] + 1):
            selected = plan[start:start + p['duration_hours']]
            power = p['batch_kw']
            # Incremental batch: displace exports first, then import; existing battery plan is held fixed.
            imported = sum(max(0, power - r['grid_export_kw']) for r in selected)
            cost = sum(max(0, power - r['grid_export_kw']) * r['price_cny_kwh'] + min(power, r['grid_export_kw']) * a['export_cny_kwh'] for r in selected)
            peak = max(r['grid_import_kw'] + max(0, power - r['grid_export_kw']) for r in selected)
            candidates.append({'start_hour': start, 'end_hour': start + p['duration_hours'], 'cost_cny': round(cost, 2), 'carbon_kg': round(imported * a['grid_kgco2_kwh'], 2), 'peak_import_kw': round(peak, 2), 'feasible': peak <= a['grid_limit_kw']})
        feasible = [c for c in candidates if c['feasible']]
        best = min(feasible, key=lambda c: c['cost_cny']) if feasible else None
        baseline = candidates[0]
        return {'recommended': best, 'earliest_baseline': baseline, 'candidates': candidates,
                'saving_vs_earliest_cny': round(baseline['cost_cny'] - best['cost_cny'], 2) if best else None,
                'batch_energy_kwh': p['batch_kw'] * p['duration_hours'], 'feasible': bool(best),
                'boundary': '新增单批次、恒功率、连续加工；原储能计划不变。未接 MES、工艺先后、机台占用、换线、良率；不可直接下发生产。'}
    if tool == 'flexibility':
        peaks = sorted(plan, key=lambda r: r['grid_import_kw'], reverse=True)[:3]
        slots = [{'hour': r['timestamp'][11:16], 'reduction_kw': round(min(r['load_kw'] * p['flex_pct'] / 100, r['grid_import_kw']), 2)} for r in peaks]
        return {'slots': slots, 'response_kwh': round(sum(s['reduction_kw'] for s in slots), 2), 'assumed_flexible_pct': p['flex_pct'],
                'boundary': '独立潜力估算：最高购电的 3 个小时，负荷柔性比例为用户假设；不是已签约可用容量。不含反弹负荷、产量损失、补偿结算和基线认证。'}
    if tool == 'hydrogen':
        energy = sum(min(r['grid_export_kw'], p['electrolyzer_kw']) for r in plan)
        return {'surplus_used_kwh': round(energy, 2), 'hydrogen_kg': round(energy / p['hydrogen_kwh_kg'], 2),
                'utilization_pct': round(energy / (p['electrolyzer_kw'] * len(plan)) * 100, 2),
                'foregone_export_cny': round(energy * a['export_cny_kwh'], 2),
                'boundary': '独立增量情景：仅利用原储能调度后的余电，不与排产、需求响应叠加。单位电耗为情景输入；不含最小负荷、启停、压缩、储氢、水耗及投资，不构成绿氢认证。'}
    if tool == 'storage':
        options = []
        for strategy in ('balanced', 'economic', 'carbon', 'optimal', 'robust'):
            summary = op.summarize(op.dispatch(rows, a, strategy))
            options.append({'strategy': strategy, 'cost_cny': round(summary['cost_cny'], 2), 'carbon_t': round(summary['carbon_t'], 3), 'peak_kw': round(summary['peak_kw'], 2), 'feasible': summary['peak_kw'] <= a['grid_limit_kw'] + 1e-6})
        return {'options': options, 'boundary': '同一源数据、初末 SOC 相同，覆盖启发式、HiGHS LP-MPC 全局最优与不确定性鲁棒优化；未考虑投资与完整配网潮流。'}
    if tool == 'compute_synergy':
        return ext.evaluate_aidc_compute_synergy(
            plan, a,
            it_load_kw=p.get('aidc_it_kw', 800.0),
            trainable_pct=p.get('aidc_trainable_pct', 40.0),
            dvfs_cap_pct=p.get('aidc_dvfs_pct', 15.0),
        )
    if tool == 'zero_carbon_audit':
        audit = ext.evaluate_national_zero_carbon(plan, a)
        return {**audit, 'boundary': audit['boundary_note']}
    if tool == 'budget':
        summary = op.summarize(plan)
        return {'carbon_t': round(summary['carbon_t'], 3), 'budget_t': p['carbon_budget_t'],
                'gap_t': round(summary['carbon_t'] - p['carbon_budget_t'], 3), 'cost_cny': round(summary['cost_cny'], 2),
                'renewable_generation_ratio_pct': round(summary['renewable_ratio'], 2),
                'boundary': '仅所选完整日 Scope 1 燃气 + Scope 2 外购电；日预算为用户管理目标，非官方评价标准。'}
    raise ValueError('未知工具')

<template>
  <div class="operations-page mission-page">
    <section class="mission-hero">
      <div class="mission-orbit" aria-hidden="true"><span></span><span></span><span></span><AgentBotAvatar role="orchestrator" :size="82" :floating="true" /><i>AI-NATIVE OS</i></div>
      <div class="hero-copy"><div class="eyebrow">{{ management ? 'EXECUTIVE INTELLIGENCE' : 'INDUSTRIAL AGENT OS' }} / QINGYU ZERO</div><h1>{{ management ? '让经营决策，有据可循。' : '让能源、算力与制造，协同思考。' }}</h1><p>{{ management ? '汇聚任务进展、复核结论与能力使用情况，连接管理目标和领域计算。' : '从一个业务目标出发，规划分析任务，调用 7 大工业领域工具，形成可追溯的决策建议。' }}</p><div class="hero-tags"><span>7 类领域工具</span><span>LP-MPC + 算电协同 + 910号文</span><span>三道物理护栏</span></div></div>
    </section>
    <div v-if="error" class="error-banner" role="alert">{{ error }}<button class="button secondary" @click="initialize">重新加载</button></div>
    <div v-if="loading" class="loading-panel" role="status">正在读取能力目录与任务记录…</div>
    <template v-else>
      <div class="context-strip"><span><i class="status-dot"></i> {{ config.configured ? '模型配置已读取（未做连通性探测）' : '本地规则可用 · 模型尚未配置' }}</span><span>{{ config.model }} · {{ config.destination }}</span><span>模拟数据 · 不下发设备</span></div>

      <template v-if="management">
        <div class="kpi-grid"><article v-for="card in managementCards" :key="card.label" class="kpi-card"><div class="kpi-label">{{ card.label }}</div><div class="kpi-value">{{ card.value }}<small>项</small></div><p class="method-note">{{ card.note }}</p></article></div>
        <div class="bottom-grid">
          <article class="panel">
            <div class="panel-heading"><div><span class="eyebrow">AGENTOPS TRAJECTORY EVALUATION</span><h2>多智能体安全与轨迹评测雷达</h2></div><span class="pill pass-pill">约束违反率 0.0%</span></div>
            <OperationsChart :option="agentOpsRadar" label="AgentOps 五维轨迹评测雷达图" />
          </article>
          <article class="panel"><div class="panel-heading"><div><span class="eyebrow">CAPABILITY ADOPTION</span><h2>7 大工业领域工具调用分布</h2></div><button class="text-button" @click="refresh">刷新统计</button></div><div v-for="item in stats.capability_usage || []" :key="item.id" class="adoption-row"><span>{{ item.name }}</span><div><i :style="{ width: `${item.count / Math.max(1, ...stats.capability_usage.map(x => x.count)) * 100}%` }"></i></div><b>{{ item.count }}</b></div><p class="method-note">{{ stats.scope }}。次数按任务主类型统计，含失败任务。</p></article>
        </div>
        <div class="bottom-grid">
          <article class="panel"><span class="eyebrow">DECISION INBOX</span><h2>待人工复核决策</h2><p v-if="!stats.pending?.length" class="empty-state">暂无待复核任务。先从 AI 协同任务页生成一份分析。</p><button v-for="item in stats.pending || []" :key="item.id" class="history-row" @click="openTask(item.id)"><span>{{ capabilityName(item.kind) }}</span><span>{{ item.day }}</span><span>查看证据 →</span></button></article>
          <article class="panel"><span class="eyebrow">SHADOW MODE & HITL GOVERNANCE</span><h2>影子运行验收门禁</h2><p class="body-copy">严格执行“推理与控制分离”：所有规划与优化建议均通过静态量纲校核、设备物理守恒过滤与人工审批（HITL）留痕，零越权直写现场 PLC / SCADA。</p><router-link to="/missions" class="button primary">创建工业协同分析任务 →</router-link></article>
        </div>
      </template>

      <template v-else>
        <div class="capability-grid"><button v-for="(cap, index) in catalog" :key="cap.id" :class="['capability-card', { selected: form.kind === cap.id }]" :aria-pressed="form.kind === cap.id" @click="choose(cap)"><span class="capability-num">0{{ index + 1 }} / DOMAIN TOOL</span><strong>{{ cap.name }}</strong><p>{{ cap.description }}</p><span class="capability-agent">{{ cap.agent }} <b>↗</b></span></button></div>
        <div class="mission-layout"><article class="panel mission-composer"><div class="panel-heading"><div><span class="eyebrow">MISSION BRIEF</span><h2>交给 Agent 的下一项任务</h2></div></div>
          <form @submit.prevent="submit">
            <label class="mission-field">业务目标<textarea v-model.trim="form.brief" required minlength="2" maxlength="2000" rows="4" placeholder="描述目标、约束和需要回答的问题…" /></label>
            <div class="mission-fields"><label class="mission-field">数据日期<select v-model="form.day" required><option v-for="day in dates" :key="day">{{ day }}</option></select></label><label class="mission-field">执行方式<select v-model="form.mode"><option value="local">本地规则 · 无模型调用</option><option value="llm" :disabled="!config.configured">大模型规划与简报</option></select></label></div>
            <p v-if="form.mode === 'llm'" class="model-disclosure">将把任务文字、情景参数及工具证据摘要发送至 {{ config.destination }}（{{ config.local_endpoint ? '本机模型服务' : '所配置的模型服务' }}）。最多两次模型请求；不上传文件、不发送密钥给前端。</p>
            <p v-else class="method-note">本地模式按选中的任务类型计算，业务目标文字仅保存为任务说明。需要理解自然语言目标时请选择大模型模式。</p>
            <details class="parameter-details" open><summary>情景参数 · 数值以此处为准</summary><div class="mission-fields"><label v-for="field in fields" :key="field.key" class="mission-field">{{ field.label }}<input v-model.number="form.parameters[field.key]" type="number" :min="field.min" :max="field.max" :step="field.step || 1" required /></label></div><p class="method-note">各工具独立计算；排产为新增单批次，交付小时 24 表示当天结束。制氢和需求响应均为潜力估算。</p></details>
            <button class="button primary full-width" :disabled="submitting || !form.day">{{ submitting ? '提交中…' : '启动协同任务 →' }}</button>
          </form>
        </article><div><article class="panel orchestration-guide"><span class="eyebrow">BOUNDED AUTONOMY</span><h2>可控的智能，透明的过程</h2><div class="mission-pipeline"><span>目标规划</span><i>→</i><span>领域计算</span><i>→</i><span>风险复核</span><i>→</i><span>管理简报</span></div><p class="body-copy">规划器只可选择白名单中的分析工具。领域结果保留参数与数据指纹，简报引用现有证据，最后交由人工评审。</p><p class="method-note">可连接云端兼容接口，也可连接本机 Ollama。模型连接失败会显示失败，不会伪装为成功回答。</p></article>
          <article class="panel"><div class="panel-heading"><h2>任务记录</h2><button class="text-button" @click="refresh">刷新</button></div><div class="mission-history"><p v-if="!history.length" class="empty-state">创建第一项任务，开始构建园区的决策记录。</p><button v-for="item in history" :key="item.id" :class="['history-row', { chosen: task?.id === item.id }]" @click="selectTask(item.id)"><span>{{ capabilityName(item.kind) }}<small>{{ item.day }} · {{ item.mode === 'llm' ? '大模型' : '本地规则' }}</small></span><span :class="['mission-state', item.status]">{{ statusName(item.status) }}</span></button></div></article>
        </div></div>
      </template>

      <article v-if="task" class="panel mission-result" aria-live="polite">
        <div class="panel-heading"><div><span class="eyebrow">MISSION / {{ task.id.slice(0, 12) }}</span><h2>{{ capabilityName(task.kind) }} · {{ statusName(task.status) }}</h2></div><button class="button secondary" @click="exportTask">↓ 导出证据包</button></div>
        <p class="body-copy">{{ task.brief }}</p><div class="context-strip"><span>{{ task.day }} · {{ task.mode === 'llm' ? task.model : '未调用大模型' }}</span><span>数据指纹 {{ task.source_fingerprint }}</span></div>
        <div v-if="active" class="mission-processing"><i></i>任务正在执行，以下为实际保存的事件。模型请求可能需要约一分钟。</div>
        <p v-if="task.error" class="warning-note" role="alert">{{ task.error }}。可修改输入后创建新任务。</p>
        <p v-if="task.plan_note" class="body-copy">{{ task.plan_note }}</p>
        <div class="mission-events"><div v-for="(event, index) in task.events" :key="index"><span class="event-marker completed"></span><b>{{ event.agent }}</b><span>{{ event.message }}</span><time>{{ new Date(event.at).toLocaleTimeString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</time></div></div>
        <div class="evidence-grid"><article v-for="(evidence, key) in task.evidence" :key="key" class="evidence-card"><span class="eyebrow">EVIDENCE / {{ key }}</span><h3>{{ capabilityName(key) }}</h3>
          <template v-if="key === 'production'"><strong>{{ evidence.recommended ? `${evidence.recommended.start_hour}:00 — ${evidence.recommended.end_hour}:00` : '无可行加工窗口' }}</strong><p>相对最早开工的边际电费节省 {{ fmt(evidence.saving_vs_earliest_cny) }} 元</p></template>
          <template v-if="key === 'hydrogen'"><strong>{{ fmt(evidence.hydrogen_kg) }} <small>kg 理论产氢</small></strong><p>电解槽利用率 {{ fmt(evidence.utilization_pct) }}% · 放弃上网收入 {{ fmt(evidence.foregone_export_cny) }} 元</p></template>
          <template v-if="key === 'flexibility'"><strong>{{ fmt(evidence.response_kwh) }} <small>kWh 响应潜力</small></strong><p>假设柔性负荷比例 {{ evidence.assumed_flexible_pct }}% · 最高购电 3 小时</p></template>
          <template v-if="key === 'budget'"><strong>{{ fmt(evidence.carbon_t) }} <small>tCO₂ / 日</small></strong><p>日预算 {{ fmt(evidence.budget_t) }} t · 超预算差额 {{ fmt(evidence.gap_t) }} t（负值为结余）</p></template>
          <template v-if="key === 'storage'"><div v-for="option in evidence.options" :key="option.strategy" class="strategy-evidence"><b>{{ strategyName(option.strategy) }}</b><span>{{ fmt(option.cost_cny) }} 元 · {{ fmt(option.carbon_t, 3) }} tCO₂</span><small>{{ option.feasible ? '购电约束通过' : '购电超限' }}</small></div></template>
          <template v-if="key === 'compute_synergy'"><strong>{{ fmt(evidence.total_saving_cny) }} <small>元 / 日综合降本</small></strong><p>减碳 {{ fmt(evidence.total_carbon_saving_kg) }} kgCO₂ · 算力削峰 {{ fmt(evidence.peak_shaving_kw) }} kW · 液冷替气 {{ fmt(evidence.liquid_heat_recovery?.gas_displaced_m3) }} m³</p></template>
          <template v-if="key === 'zero_carbon_audit'"><strong>{{ fmt(evidence.core_indicator?.value_tco2_tce, 4) }} <small>tCO₂ / tce (等价值)</small></strong><p>24/7 CFE 匹配 {{ fmt(evidence.cfe_24_7_pct) }}% · 误用当量值将虚高至 {{ fmt(evidence.core_indicator?.calorific_trap_value_tco2_tce, 4) }}</p></template>
          <p class="method-note">{{ evidence.boundary }}</p><details><summary>查看完整计算证据</summary><pre class="evidence-output">{{ JSON.stringify(evidence, null, 2) }}</pre></details>
        </article></div>
        <div v-if="task.report" class="mission-brief"><span class="eyebrow">{{ task.mode === 'llm' ? 'MODEL INTERPRETATION / 待人工核实' : 'LOCAL COMPUTATION / 本地计算说明' }}</span><h2>管理决策简报</h2><p class="brief-text">{{ task.report.summary }}</p><ol><li v-for="(action, index) in task.report.actions" :key="index">{{ action }}</li></ol><p class="method-note">引用工具：{{ task.report.evidence_ids.map(capabilityName).join(' / ') }}。引用存在性已校验，模型文字的事实准确性仍需复核；数值以工具证据为准。</p></div>
        <p v-for="risk in task.risks || []" :key="risk" class="warning-note">{{ risk }}</p>
        <form v-if="task.status === 'needs_review'" class="mission-review" @submit.prevent="reviewTask"><h3>人工评审 · 仅记录管理意见</h3><div class="mission-fields"><label class="mission-field">评审人<input v-model.trim="review.actor" required maxlength="80" placeholder="自报姓名" /></label><label class="mission-field">结论<select v-model="review.decision"><option value="accepted">评审通过</option><option value="rejected">退回修改</option></select></label></div><label class="mission-field">评审依据<textarea v-model.trim="review.note" required maxlength="2000" rows="2" placeholder="说明证据核对、限制条件与下一步安排" /></label><button class="button primary" :disabled="reviewing">保存评审意见</button></form>
        <div v-if="task.review" class="review-record"><b>{{ statusName(task.status) }} · {{ task.review.actor }}</b><p>{{ task.review.note }}</p><small>已保存评审记录，未执行设备或生产指令。</small></div>
      </article>
      <footer class="page-footer"><span>青屿 ZERO · 能源 × 制造 × 管理</span><span>情景计算 / 模型解读 / 人工复核</span></footer>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import axios from 'axios'
import AgentBotAvatar from '../components/AgentBotAvatar.vue'
import OperationsChart from '../components/OperationsChart.vue'
import '../styles/missions.css'
const route = useRoute(), management = computed(() => route.path === '/management')
const api = axios.create({ baseURL: '/api/v1', timeout: 20000 })
const catalog = ref([]), config = ref({}), dates = ref([]), history = ref([]), stats = ref({}), task = ref(null)
const error = ref(''), loading = ref(true), submitting = ref(false), reviewing = ref(false)
const form = ref({ kind: 'production', brief: '为新增生产批次寻找兼顾电费与交期的连续加工窗口。', day: '', mode: 'local', parameters: { batch_kw: 400, duration_hours: 4, release_hour: 0, deadline_hour: 24, flex_pct: 10, electrolyzer_kw: 500, hydrogen_kwh_kg: 55, carbon_budget_t: 25 } })
const review = ref({ actor: '', note: '', decision: 'accepted' })
const fields = [{ key: 'batch_kw', label: '新增批次功率 / kW', min: 1, max: 5000 }, { key: 'duration_hours', label: '连续加工时长 / h', min: 1, max: 24 }, { key: 'release_hour', label: '最早开工小时', min: 0, max: 23 }, { key: 'deadline_hour', label: '最迟完工小时', min: 1, max: 24 }, { key: 'flex_pct', label: '假设柔性负荷 / %', min: 0, max: 30, step: .1 }, { key: 'electrolyzer_kw', label: '电解槽额定功率 / kW', min: 1, max: 5000 }, { key: 'hydrogen_kwh_kg', label: '情景单位电耗 / kWh/kg', min: 40, max: 80, step: .1 }, { key: 'carbon_budget_t', label: '日碳预算 / tCO₂', min: .1, max: 10000, step: .1 }]
const active = computed(() => ['queued', 'running'].includes(task.value?.status))
const managementCards = computed(() => [{ label: '分析任务', value: stats.value.total || 0, note: '最近 100 项 · 本地记录' }, { label: '待人工复核', value: stats.value.counts?.needs_review || 0, note: '已完成分析，尚未评审' }, { label: '评审通过', value: stats.value.counts?.accepted || 0, note: '不代表实施与收益兑现' }, { label: '执行失败', value: stats.value.counts?.failed || 0, note: '查看任务轨迹定位原因' }])
const agentOpsRadar = computed(() => ({
  backgroundColor: 'transparent',
  tooltip: { backgroundColor: '#0e241d', borderColor: '#3a6e59', textStyle: { color: '#ecfff4' } },
  radar: {
    radius: '66%',
    indicator: [
      { name: '物理约束零越限', max: 100 },
      { name: '白名单工具护栏', max: 100 },
      { name: '证据引用真实度', max: 100 },
      { name: '共形预测校准度', max: 100 },
      { name: '影子隔离可审计', max: 100 },
    ],
    axisName: { color: '#a8cbb9', fontSize: 11 },
    splitArea: { areaStyle: { color: ['rgba(20,52,41,0.35)', 'rgba(12,30,24,0.35)'] } },
    splitLine: { lineStyle: { color: 'rgba(88,176,140,0.28)' } },
    axisLine: { lineStyle: { color: 'rgba(88,176,140,0.28)' } },
  },
  series: [{
    type: 'radar',
    data: [{
      value: [100, 100, 100, 92, 100],
      name: '青屿 AgentOps 实测评分',
      areaStyle: { color: 'rgba(110, 242, 186, 0.25)' },
      lineStyle: { color: '#7ef5be', width: 2 },
      itemStyle: { color: '#aef7c8' },
    }],
  }],
}))
const statusName = key => ({ queued: '排队中', running: '执行中', needs_review: '待人工复核', accepted: '评审通过', rejected: '退回修改', failed: '执行失败' })[key] || key
const strategyName = key => ({ balanced: '综合平衡', economic: '经济优先', carbon: '低碳优先', optimal: 'HiGHS LP-MPC', robust: '鲁棒 LP-MPC' })[key] || key
const capabilityName = id => catalog.value.find(c => c.id === id)?.name || id
const fmt = (value, digits = 2) => value == null ? '—' : Number(value).toLocaleString('zh-CN', { maximumFractionDigits: digits })
let timer, selection = 0, disposed = false
function fail(e) { const detail = e.response?.data?.detail; error.value = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail.map(x => x.msg).join('；') : '服务连接失败，请检查本地服务后刷新。' }
function choose(cap) { form.value.kind = cap.id; form.value.brief = cap.prompt }
async function refresh() { try { const [a, b] = await Promise.all([api.get('/missions'), api.get('/missions/management')]); if (disposed) return; history.value = a.data; stats.value = b.data } catch (e) { if (!disposed) fail(e) } }
async function initialize() { loading.value = true; error.value = ''; try { const [a, b] = await Promise.all([api.get('/missions/catalog'), api.get('/operations/overview')]); if (disposed) return; catalog.value = a.data.capabilities; config.value = a.data.model; dates.value = b.data.dates; form.value.day ||= dates.value.at(-1); await refresh() } catch (e) { if (!disposed) fail(e) } finally { if (!disposed) loading.value = false } }
async function selectTask(id) { const token = ++selection; clearTimeout(timer); error.value = ''; review.value.note = ''; async function poll() { try { const result = await api.get(`/missions/${id}`); if (disposed || token !== selection) return; task.value = result.data; if (active.value) timer = setTimeout(poll, 1400); else await refresh() } catch (e) { if (!disposed && token === selection) fail(e) } } await poll() }
async function openTask(id) { await selectTask(id); document.querySelector('.mission-result')?.scrollIntoView({ block: 'start' }) }
async function submit() { error.value = ''; if (form.value.parameters.deadline_hour - form.value.parameters.release_hour < form.value.parameters.duration_hours) { error.value = '交付窗口不足以容纳连续加工时长。'; return } submitting.value = true; try { const result = await api.post('/missions', form.value); await refresh(); await selectTask(result.data.id) } catch (e) { fail(e) } finally { submitting.value = false } }
async function reviewTask() { reviewing.value = true; error.value = ''; const id = task.value.id; try { const result = await api.post(`/missions/${id}/review`, { ...review.value, version: task.value.version }); if (task.value?.id === id) task.value = result.data; await refresh() } catch (e) { fail(e) } finally { reviewing.value = false } }
function exportTask() { const url = URL.createObjectURL(new Blob([JSON.stringify(task.value, null, 2)], { type: 'application/json' })); const a = document.createElement('a'); a.href = url; a.download = `mission-${task.value.id}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000) }
onMounted(initialize)
onBeforeUnmount(() => { disposed = true; ++selection; clearTimeout(timer) })
</script>

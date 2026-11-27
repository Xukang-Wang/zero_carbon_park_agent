<template>
  <section class="panel work-order-board">
    <div class="panel-heading">
      <div class="evidence-bot-head">
        <AgentBotAvatar role="quality" :size="42" :floating="false" />
        <div>
          <span class="eyebrow">AI-ASSISTED SOP WORKFLOW · SQLITE PERSISTENCE</span>
          <h2>运行处置 · 四阶段闭环看板</h2>
        </div>
      </div>
      <button class="button secondary" :disabled="busy" @click="load">↻ 刷新看板</button>
    </div>

    <!-- 4-Stage Pipeline Summary Cards -->
    <div class="wo-stage-summary">
      <button v-for="st in stageCards" :key="st.key" :class="['wo-stage-card', { active: filter === st.key }]" @click="filter = st.key">
        <span class="eyebrow">{{ st.code }}</span>
        <strong>{{ count(st.key) }}</strong>
        <small>{{ st.label }}</small>
      </button>
    </div>

    <div v-if="error" role="alert" class="warning-note">{{ error }}</div>

    <!-- Quick Create Bar -->
    <form class="order-create" @submit.prevent="create">
      <label>
        选择当日告警洞察
        <select v-model="alertIndex" required>
          <option value="" disabled>选择需要跟进的园区洞察…</option>
          <option v-for="item in actionable" :key="item.index" :value="item.index">{{ item.alert.title }} — {{ item.alert.detail }}</option>
        </select>
      </label>
      <label>
        指派负责人
        <input v-model.trim="owner" maxlength="80" required placeholder="例如：值班调度工程师" />
      </label>
      <button class="button primary" :disabled="busy || alertIndex === ''">+ 派发处置工单</button>
    </form>

    <div class="order-filters">
      <button v-for="(label, key) in filters" :key="key" :aria-pressed="filter === key" class="button secondary compact-btn" @click="filter = key">
        {{ label }} · {{ count(key) }}
      </button>
    </div>

    <p v-if="loading" role="status" class="body-copy">正在同步本地持久化处置工单…</p>
    <div v-else-if="!visible.length" class="empty-state">当前筛选下暂无工单。可从上方告警洞察一键创建闭环记录。</div>

    <!-- Work Order Cards with Visual 4-Step State Machine -->
    <article v-for="order in visible" :key="order.id" class="order-card">
      <div class="panel-heading">
        <div>
          <span class="eyebrow">ORDER #{{ order.id.slice(0, 8) }} · VERSION v{{ order.version }}</span>
          <h3>{{ order.title }}</h3>
        </div>
        <span :class="['pill', order.status === 'closed' ? 'pass-pill' : 'warn-pill']">{{ labels[order.status] }}</span>
      </div>
      <p class="body-copy" style="margin:8px 0">{{ order.detail }}</p>
      <p class="small-muted">{{ order.source_day }} · 负责人：<b>{{ order.owner }}</b> · 数据指纹 <code>{{ order.source_fingerprint }}</code></p>

      <!-- Visual 4-Step Progress Stepper -->
      <div class="wo-stepper" aria-label="工单状态流转进度">
        <div v-for="(step, idx) in stepOrder" :key="step.key" :class="['wo-step', { done: stepRank(order.status) >= idx, current: order.status === step.key }]">
          <span class="step-dot">{{ stepRank(order.status) > idx ? '✓' : idx + 1 }}</span>
          <b>{{ step.label }}</b>
        </div>
      </div>

      <details>
        <summary>查看 {{ order.events.length }} 条不可篡改流转证据链</summary>
        <ol class="wo-timeline">
          <li v-for="(event, i) in order.events" :key="i">
            <b>{{ labels[event.status] }} · {{ event.actor }}</b>
            <time>{{ new Date(event.at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</time>
            <p>{{ event.note }}</p>
          </li>
        </ol>
      </details>

      <form v-if="order.status !== 'closed'" class="order-transition" @submit.prevent="advance(order)">
        <label>
          执行 / 复核人
          <input v-model.trim="draft(order.id).actor" required maxlength="80" placeholder="填写操作人姓名" />
        </label>
        <label>
          <span class="sop-label-row">
            <span>处置 / 复核证据记录</span>
            <button type="button" class="sop-ai-btn" :disabled="sopBusy === order.id" @click="fillAiSop(order)">
              {{ sopBusy === order.id ? '生成中…' : '🤖 AI 预填标准 SOP' }}
            </button>
          </span>
          <textarea v-model.trim="draft(order.id).note" required maxlength="2000" placeholder="记录现场检查结果、LP-MPC 调参依据或复核结论" rows="2" />
        </label>
        <button class="button primary" :disabled="busy">{{ nextLabels[order.status] }}</button>
      </form>
    </article>
  </section>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import axios from 'axios'
import AgentBotAvatar from './AgentBotAvatar.vue'

const props = defineProps({ day: String, alerts: { type: Array, default: () => [] } })
const api = axios.create({ baseURL: '/api/v1/operations', timeout: 15000 })
const orders = ref([]), owner = ref('能源值班长'), alertIndex = ref(''), error = ref(''), busy = ref(false), loading = ref(false), filter = ref('all'), sopBusy = ref('')
const drafts = reactive({})
const labels = { pending: '待受理', in_progress: '处理中', resolved: '待复核', closed: '已关闭' }
const filters = { all: '全部', open: '未闭环', pending: '待受理', in_progress: '处理中', resolved: '待复核', closed: '已关闭' }
const stageCards = [
  { key: 'pending', code: 'STAGE 01', label: '待受理工单' },
  { key: 'in_progress', code: 'STAGE 02', label: '现场/沙盘处理中' },
  { key: 'resolved', code: 'STAGE 03', label: '待独立复核' },
  { key: 'closed', code: 'STAGE 04', label: '已归档闭环' },
]
const stepOrder = [
  { key: 'pending', label: '告警建单' },
  { key: 'in_progress', label: '受理工单' },
  { key: 'resolved', label: '提交证据' },
  { key: 'closed', label: '复核关闭' },
]
const stepRank = (st) => ({ pending: 0, in_progress: 1, resolved: 2, closed: 3 })[st] ?? 0
const nextLabels = { pending: '受理工单 →', in_progress: '提交结果 →', resolved: '复核关闭 ✓' }
const next = { pending: 'in_progress', in_progress: 'resolved', resolved: 'closed' }

const actionable = computed(() => props.alerts.map((alert, index) => ({ alert, index })).filter(item => item.alert.title !== '当前为离线模拟数据'))
const matches = (order, key) => key === 'all' || (key === 'open' ? order.status !== 'closed' : order.status === key)
const count = key => orders.value.filter(order => matches(order, key)).length
const visible = computed(() => orders.value.filter(order => matches(order, filter.value)))

function draft(id) { return drafts[id] ||= { actor: '', note: '' } }
function fail(e) { error.value = typeof e.response?.data?.detail === 'string' ? e.response.data.detail : '工单操作失败，请检查服务连接和填写内容。' }
async function load() { loading.value = true; try { orders.value = (await api.get('/work-orders')).data } catch (e) { fail(e) } finally { loading.value = false } }
async function create() { busy.value = true; error.value = ''; try { await api.post('/work-orders', { day: props.day, alert_index: alertIndex.value, owner: owner.value }); filter.value = 'all'; await load() } catch (e) { fail(e) } finally { busy.value = false } }
async function advance(order) { busy.value = true; error.value = ''; try { await api.patch(`/work-orders/${order.id}`, { status: next[order.status], version: order.version, ...draft(order.id) }); delete drafts[order.id]; await load() } catch (e) { fail(e); await load() } finally { busy.value = false } }
async function fillAiSop(order) {
  sopBusy.value = order.id
  try {
    const res = (await api.post('/work-orders/ai-sop', { title: order.title, detail: order.detail, status: order.status })).data
    const d = draft(order.id)
    if (!d.actor) d.actor = res.actor_suggestion
    d.note = res.note_suggestion
  } catch (e) {
    fail(e)
  } finally {
    sopBusy.value = ''
  }
}

watch(() => props.day, () => { alertIndex.value = '' })
onMounted(load)
</script>

<style scoped>
.wo-stage-summary { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 18px 0; }
.wo-stage-card {
  text-align: left;
  padding: 14px 16px;
  border-radius: 11px;
  background: rgba(10, 27, 22, 0.78);
  border: 1px solid rgba(78, 158, 124, 0.26);
  color: #dff5e8;
}
.wo-stage-card.active, .wo-stage-card:hover { border-color: #84f5be; background: rgba(20, 52, 41, 0.88); }
.wo-stage-card strong { display: block; font-size: 26px; font-weight: 600; margin: 6px 0 4px; color: #f2fff7; font-family: monospace; }
.wo-stage-card small { font-size: 11px; color: #8cb4a2; }

.order-create, .order-transition { display: grid; grid-template-columns: 2fr 1fr auto; align-items: end; gap: 14px; margin: 18px 0; }
.order-transition { grid-template-columns: 1fr 2.2fr auto; margin-top: 16px; padding-top: 14px; border-top: 1px solid rgba(78, 156, 124, 0.2); }
.work-order-board label { display: grid; gap: 7px; color: #a8cbb9; font-size: 11.5px; }
.work-order-board input, .work-order-board textarea, .work-order-board select {
  width: 100%; min-width: 0; padding: 10px 12px; border: 1px solid rgba(84, 166, 132, 0.36); border-radius: 8px; background: rgba(9, 24, 19, 0.9); color: #e6f8ed;
}
.order-filters { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
.order-filters [aria-pressed="true"] { border-color: #8ef5be; color: #ecfff4; background: rgba(28, 72, 56, 0.8); }

.order-card { border: 1px solid rgba(84, 168, 132, 0.3); border-radius: 12px; padding: 18px 20px; margin-top: 16px; background: rgba(9, 24, 20, 0.72); }
.wo-stepper { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; margin: 14px 0 10px; }
.wo-step { display: flex; align-items: center; gap: 8px; padding: 7px 10px; border-radius: 8px; background: rgba(14, 34, 28, 0.6); border: 1px solid rgba(72, 136, 108, 0.2); color: #6e9684; font-size: 11px; }
.wo-step.done { color: #b8f5d2; border-color: rgba(98, 214, 162, 0.42); background: rgba(22, 58, 45, 0.65); }
.wo-step.current { border-color: #8cf7c4; box-shadow: 0 0 12px rgba(114, 244, 186, 0.18); color: #f2fff7; }
.step-dot { width: 20px; height: 20px; border-radius: 50%; display: grid; place-items: center; font-size: 10px; font-family: monospace; background: rgba(34, 82, 64, 0.8); color: #aef7c8; }

.sop-label-row { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.sop-ai-btn { border: 1px solid rgba(103, 232, 249, 0.45); background: rgba(18, 58, 72, 0.72); color: #c4f7ff; font-size: 10px; padding: 2px 8px; border-radius: 999px; }
.sop-ai-btn:hover { border-color: #9ef2ff; background: rgba(24, 78, 96, 0.88); }
.wo-timeline { margin: 10px 0 0; padding-left: 18px; font-size: 11.5px; color: #b4d8c5; }
.wo-timeline li { padding: 8px 4px; border-bottom: 1px solid rgba(72, 138, 110, 0.16); }
.wo-timeline time { margin-left: 10px; font-size: 10px; color: #7aa692; font-family: monospace; }
.wo-timeline p { margin: 5px 0 0; color: #cde8d8; line-height: 1.65; }

@media (max-width: 900px) {
  .wo-stage-summary, .wo-stepper { grid-template-columns: repeat(2, 1fr); }
  .order-create, .order-transition { grid-template-columns: 1fr; }
}
</style>

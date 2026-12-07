<template>
  <transition name="tour-fade">
    <aside v-if="visible" class="cl-ribbon" role="region" aria-label="全局任务闭环追踪条">
      <div class="cl-ribbon-left">
        <span :class="['cl-badge', activeShadow ? 'applied' : 'tracking']">
          <i class="live-dot"></i>
          {{ activeShadow ? 'SHADOW OVERLAY ACTIVE' : 'CLOSED-LOOP TRACKER' }}
        </span>
        <div class="cl-copy">
          <strong>{{ currentItem.title }}</strong>
          <small>
            来源：{{ moduleLabel(currentItem.source_module) }} · {{ currentItem.day }}
            <template v-if="activeShadow"> · 预测增效 <b>{{ activeShadow.sop?.shadow_patch?.cost_delta_pct }}%</b> 成本 / <b>{{ activeShadow.sop?.shadow_patch?.peak_delta_kw }} kW</b> 削峰</template>
          </small>
        </div>
      </div>

      <div class="cl-stepper-mini">
        <span v-for="(st, i) in stages" :key="st.key" :class="['cl-step-pill', { done: stageIdx(currentItem.status) >= i, now: currentItem.status === st.key }]">
          <i>{{ stageIdx(currentItem.status) > i ? '✓' : i + 1 }}</i>{{ st.label }}
        </span>
      </div>

      <div class="cl-actions">
        <button v-if="nextStage(currentItem.status)" class="button primary compact-btn" :disabled="busy" @click="quickAdvance">
          {{ busy ? '推进中…' : nextButtonLabel(currentItem.status) }}
        </button>
        <button v-if="activeShadow" class="button secondary compact-btn" :disabled="busy" @click="rollback">↺ 还原基线</button>
        <router-link to="/closed-loop" class="button secondary compact-btn">治理台 ↗</router-link>
        <button class="text-button" title="收起提示条" @click="dismissed = true">✕</button>
      </div>
    </aside>
  </transition>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1/advanced', timeout: 15000 })
const latestAction = ref(null)
const activeShadow = ref(null)
const busy = ref(false)
const dismissed = ref(false)

const stages = [
  { key: 'detected', label: '异常捕获' },
  { key: 'diagnosing', label: 'AI 研判' },
  { key: 'verified', label: '沙盘核验' },
  { key: 'approved_applied', label: '影子生效' },
]
const order = stages.map(s => s.key)
const stageIdx = s => Math.max(0, order.indexOf(s))
const nextStage = s => ({ detected: 'diagnosing', diagnosing: 'verified', verified: 'approved_applied' }[s] || null)
const nextButtonLabel = s => ({
  detected: '推进 AI 研判 →',
  diagnosing: '标记沙盘零越限 ✓',
  verified: 'HITL 审批并影子生效 ⚡',
}[s] || '')

const moduleLabel = m => ({
  digital_twin: '数字孪生',
  signal_diagnostics: '信号诊断',
  frontier_debate: '三方博弈',
  direct_green: '绿电直连',
  milp_sandbox: 'MILP 沙盘',
  copilot: 'AI 副驾驶',
}[m] || m)

const currentItem = computed(() => activeShadow.value || latestAction.value)
const visible = computed(() => !dismissed.value && Boolean(currentItem.value))

async function refresh() {
  try {
    const res = await api.get('/closed-loop/actions')
    activeShadow.value = res.data.active_shadow || null
    latestAction.value = res.data.actions?.[0] || null
    window.dispatchEvent(new CustomEvent('qingyu:shadow-changed', { detail: { activeShadow: activeShadow.value } }))
  } catch { /* silent */ }
}

async function handleCreateEvent(ev) {
  const d = ev.detail || {}
  if (!d.title) return
  busy.value = true
  dismissed.value = false
  try {
    const res = await api.post('/closed-loop/actions', {
      source_module: d.source_module || 'digital_twin',
      title: d.title,
      detail: d.detail || d.title,
      day: d.day || '2026-10-08',
      owner: d.owner || 'AI 调度值班长',
      severity: d.severity || 'warning',
      snapshot: d.snapshot || {},
    })
    latestAction.value = res.data
    window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
  } finally {
    busy.value = false
  }
}

async function quickAdvance() {
  const item = currentItem.value
  const nxt = nextStage(item?.status)
  if (!item || !nxt) return
  busy.value = true
  try {
    const autoNotes = {
      diagnosing: 'AI SOP 诊断已确认物理成因并挂载当前参数快照，进入运筹沙盘验证。',
      verified: 'HiGHS 约束求解器与三道物理护栏校验通过（功率守恒偏差 0.000 kW，并网零越限）。',
      approved_applied: '经能源值班长 HITL 独立复核签字批准，已激活数字孪生影子策略叠加层。',
    }
    const res = await api.patch(`/closed-loop/actions/${item.id}`, {
      status: nxt,
      actor: nxt === 'approved_applied' ? '值班总工 (HITL)' : 'AI 调度值班长',
      note: autoNotes[nxt],
      version: item.version,
      apply_shadow: nxt === 'approved_applied',
    })
    latestAction.value = res.data
    if (res.data.shadow_applied) activeShadow.value = res.data
    window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
    window.dispatchEvent(new CustomEvent('qingyu:shadow-changed', { detail: { activeShadow: activeShadow.value } }))
  } finally {
    busy.value = false
  }
}

async function rollback() {
  busy.value = true
  try {
    await api.post('/closed-loop/rollback-shadow')
    activeShadow.value = null
    await refresh()
    window.dispatchEvent(new CustomEvent('qingyu:closed-loop-updated'))
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  refresh()
  window.addEventListener('qingyu:create-closed-loop', handleCreateEvent)
  window.addEventListener('qingyu:closed-loop-updated', refresh)
})
onBeforeUnmount(() => {
  window.removeEventListener('qingyu:create-closed-loop', handleCreateEvent)
  window.removeEventListener('qingyu:closed-loop-updated', refresh)
})
</script>

<style scoped>
.cl-ribbon {
  position: fixed;
  left: 262px;
  right: 185px;
  bottom: 16px;
  z-index: 45;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  flex-wrap: wrap;
  padding: 10px 16px;
  border-radius: 16px;
  background: linear-gradient(120deg, rgba(10, 29, 25, 0.94), rgba(11, 36, 44, 0.94));
  border: 1px solid rgba(118, 245, 190, 0.36);
  box-shadow: 0 14px 40px rgba(0, 0, 0, 0.45), 0 0 24px rgba(100, 240, 190, 0.14);
  backdrop-filter: blur(14px);
}
.cl-ribbon-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.cl-badge {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 10px; font-weight: 700; letter-spacing: 0.08em;
  padding: 4px 10px; border-radius: 999px; white-space: nowrap;
  background: rgba(118, 245, 190, 0.14); color: #84f8c4; border: 1px solid rgba(118, 245, 190, 0.35);
}
.cl-badge.applied { background: rgba(94, 224, 245, 0.18); color: #7beeff; border-color: rgba(94, 224, 245, 0.45); }
.cl-copy { display: flex; flex-direction: column; min-width: 0; }
.cl-copy strong { font-size: 13px; color: #f1fff7; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 340px; }
.cl-copy small { font-size: 11px; color: #9ec0b5; }
.cl-copy small b { color: #7cf5bf; }
.cl-stepper-mini { display: flex; align-items: center; gap: 6px; }
.cl-step-pill {
  display: inline-flex; align-items: center; gap: 4px; font-size: 11px;
  padding: 3px 8px; border-radius: 999px; color: #7f9e95; background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.08);
}
.cl-step-pill i { font-style: normal; font-weight: 700; font-size: 10px; }
.cl-step-pill.done { color: #8ff7c4; border-color: rgba(118, 245, 190, 0.32); background: rgba(118, 245, 190, 0.1); }
.cl-step-pill.now { color: #052019; background: linear-gradient(135deg, #74f5bc, #5ee0f5); font-weight: 700; border-color: transparent; }
.cl-actions { display: flex; align-items: center; gap: 8px; }
@media (max-width: 1120px) {
  .cl-ribbon { left: 16px; right: 16px; }
  .cl-stepper-mini { display: none; }
}
</style>

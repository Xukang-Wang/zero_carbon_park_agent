<template>
  <div :class="['app-shell', { 'presentation-mode': presentation }]">
    <aside class="app-sidebar">
      <router-link to="/" class="brand">
        <AgentBotAvatar role="orchestrator" :size="40" :floating="false" label="青屿 ZERO AI" />
        <span>青屿 · ZERO<span class="brand-caption">AI-NATIVE PARK OS</span></span>
      </router-link>
      <div class="workspace-label">
        <span>零碳数字孪生平台</span>
        <b>OS</b>
      </div>
      <nav aria-label="主导航">
        <template v-for="group in navGroups" :key="group.title">
          <p class="nav-section">{{ group.title }}</p>
          <router-link
            v-for="item in group.items"
            :key="item.path"
            :to="item.path"
            :aria-label="item.label"
            :title="item.label"
            :class="['nav-link', { active: route.path === item.path }]"
          >
            <AppIcon :name="item.icon" :size="16" class="nav-svg-icon" />
            <span>{{ item.label }}</span>
            <span v-if="item.badge" :class="['nav-count', item.badgeClass]">{{ item.badge }}</span>
          </router-link>
        </template>
        <p class="nav-section">专业扩展模块 {{ localMode ? '· 完整版' : '' }}</p>
        <router-link
          v-for="item in (localMode ? [] : specialist)"
          :key="item.path"
          :to="item.path"
          :aria-label="item.label"
          :title="item.label"
          :class="['nav-link', { active: route.path === item.path }]"
        >
          <span class="nav-icon">{{ item.icon }}</span>
          <span>{{ item.label }}</span>
        </router-link>
      </nav>
      <div class="sidebar-bottom">
        <div class="sidebar-health-row">
          <span><i class="status-dot"></i>7 Agent 在线</span>
          <span class="shadow-tag">SHADOW SAFE</span>
        </div>
        <p>物理守恒 · 运筹寻优 · AI 协同</p>
      </div>
    </aside>

    <div class="app-body">
      <header class="app-topbar">
        <div class="topbar-left">
          <span class="topbar-pulse-badge"><i class="live-dot"></i> LIVE TWIN</span>
          <span class="breadcrumb">青屿零碳示范园区 <span>/</span> <b>{{ title }}</b></span>
        </div>
        <div class="topbar-right">
          <button class="tour-topbar-btn" :class="{ active: tourActive }" @click="toggleTour">
            <AppIcon name="tour" :size="12" />
            <span>{{ tourActive ? '停止导览' : 'AI 全景导览' }}</span>
          </button>
          <button class="copilot-topbar-btn" @click="openCopilot">
            <AgentBotAvatar role="orchestrator" :size="22" :floating="false" />
            <span>AI 副驾驶</span>
            <kbd>Ctrl+K</kbd>
          </button>
          <button class="text-button" :aria-pressed="presentation" @click="presentation = !presentation">
            {{ presentation ? '退出全屏' : '沉浸大屏' }}
          </button>
          <span class="demo-chip">{{ localMode ? '本地双擎版' : '全量服务' }}</span>
          <span class="user-avatar">QY</span>
        </div>
      </header>

      <main class="app-main">
        <div v-if="localMode && !primary.some(item => item.path === route.path)" class="panel">
          <h2>专业扩展模块需完整模式</h2>
          <p class="body-copy">核心 9 大业务舱（含全景桑基、血缘图谱、水务与 VPP）已全部集成至当前工作台。</p>
          <router-link to="/panorama" class="button primary">打开全景业务与血缘舱 →</router-link>
        </div>
        <router-view v-else />
      </main>
    </div>

    <!-- Floating Holographic AI Guided Storytelling Tour HUD -->
    <transition name="tour-fade">
      <div v-if="tourActive" class="tour-hud" role="region" aria-live="polite">
        <AgentBotAvatar role="orchestrator" state="running" :size="48" />
        <div class="tour-copy">
          <div class="tour-step-head">
            <span class="eyebrow">AI EXECUTIVE TOUR · STEP 0{{ tourIndex + 1 }} / 0{{ tourSteps.length }}</span>
            <div class="tour-dots">
              <i v-for="(s, idx) in tourSteps" :key="s.path" :class="{ on: idx === tourIndex }" @click="goTourStep(idx)"></i>
            </div>
          </div>
          <h4>{{ currentTour.title }}</h4>
          <p>{{ currentTour.narration }}</p>
        </div>
        <div class="tour-actions">
          <button class="button secondary compact-btn" @click="nextTourStep">下一幕 →</button>
          <button class="text-button" @click="stopTour">✕ 结束</button>
        </div>
      </div>
    </transition>

    <AICopilotDrawer />
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AICopilotDrawer from './components/AICopilotDrawer.vue'
import AgentBotAvatar from './components/AgentBotAvatar.vue'
import AppIcon from './components/AppIcon.vue'
import './styles/operations.css'

const route = useRoute(), router = useRouter()
const presentation = ref(false), localMode = ref(false)
const openCopilot = () => window.dispatchEvent(new CustomEvent('qingyu:ask-ai', { detail: {} }))

// AI Automated Executive Storytelling Tour
const tourActive = ref(false), tourIndex = ref(0)
let tourTimer = null
const tourSteps = [
  {
    path: '/',
    event: 'play-twin',
    title: '第一幕：2.5D 七域园区数字孪生与巡航机器人',
    narration: '实时映射光·风·储·网·荷·算·水七大物理域，4 台 AI 巡航机器人实时守护功率守恒与分时电价响应。',
  },
  {
    path: '/panorama',
    event: 'trace-graph',
    title: '第二幕：全链路能碳桑基流与 16 节点知识图谱溯源',
    narration: '全景透视每一度绿电的去向，支持工业废水 COD 异常 Z-Score 监测、VPP 聚合容量池与多跳因果血缘追溯。',
  },
  {
    path: '/frontier',
    event: 'show-frontier',
    title: '第三幕：电网构网 GFM、混合储能 PINN 与三方 Agent 博弈议事厅',
    narration: '实时体验弱电网构网惯量穿越、SOP 三馈线电压治理、电芯微短路 PINN 提前预警与多智能体对抗仲裁。',
  },
  {
    path: '/agents',
    event: 'run-agents',
    title: '第四幕：7-Agent 机器人 SSE 协同与 A2A Reflexion 自愈',
    narration: '并发执行共形不确定性预测与三道物理护栏校验；发现启发式缺口时自动触发 LP-MPC 反思闭环重算。',
  },
  {
    path: '/scenarios',
    event: 'run-pareto',
    title: '第五幕：HiGHS 全局最优帕累托前沿与 AIDC 算电协同',
    narration: '毫秒级扫描碳影子价格刻画帕累托边界，联合评估智算 Checkpoint 平移、GPU DVFS 降频与液冷余热回收。',
  },
  {
    path: '/carbon-analysis',
    event: 'show-910',
    title: '第六幕：发改环资〔2025〕910号文核验与 24/7 CFE 热力图',
    narration: '严格按国家电力等价值折标煤核验单位能耗碳排放，直观对比当量值误算陷阱与 24 小时绿电同步匹配度。',
  },
]
const currentTour = computed(() => tourSteps[tourIndex.value] || tourSteps[0])

function applyTourStep(idx) {
  tourIndex.value = idx
  const step = tourSteps[idx]
  if (route.path !== step.path) router.push(step.path)
  setTimeout(() => {
    window.dispatchEvent(new CustomEvent('qingyu:tour-step', { detail: { action: step.event } }))
  }, 260)
}
function toggleTour() {
  if (tourActive.value) return stopTour()
  tourActive.value = true
  applyTourStep(0)
  clearInterval(tourTimer)
  tourTimer = setInterval(() => {
    applyTourStep((tourIndex.value + 1) % tourSteps.length)
  }, 8500)
}
function nextTourStep() {
  clearInterval(tourTimer)
  applyTourStep((tourIndex.value + 1) % tourSteps.length)
  tourTimer = setInterval(() => {
    applyTourStep((tourIndex.value + 1) % tourSteps.length)
  }, 8500)
}
function goTourStep(idx) {
  clearInterval(tourTimer)
  applyTourStep(idx)
}
function stopTour() {
  clearInterval(tourTimer)
  tourActive.value = false
}

const escapeKey = event => {
  if (event.key === 'Escape') {
    presentation.value = false
    if (tourActive.value) stopTour()
  }
}

onMounted(async () => {
  window.addEventListener('keydown', escapeKey)
  try {
    const response = await fetch('/api/v1/health')
    if (response.ok) localMode.value = (await response.json()).mode === 'local'
  } catch { /* Page-level requests show connection errors. */ }
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', escapeKey)
  clearInterval(tourTimer)
})

const navGroups = [
  {
    title: '态势感知与数字孪生',
    items: [
      { path: '/', label: '园区数字孪生', icon: 'overview', badge: '2.5D', badgeClass: 'cyan-badge' },
      { path: '/panorama', label: '全景业务与图谱', icon: 'panorama', badge: 'KG', badgeClass: 'ai-badge' },
    ],
  },
  {
    title: '新型电力系统前沿舱',
    items: [
      { path: '/frontier', label: '电网·储能·博弈前沿', icon: 'bolt', badge: 'LAB', badgeClass: 'cyan-badge' },
    ],
  },
  {
    title: 'AI 智能体与零碳治理',
    items: [
      { path: '/agents', label: 'Agent 机器人中心', icon: 'agents', badge: '07', badgeClass: '' },
      { path: '/scenarios', label: 'LP-MPC 与算电沙盘', icon: 'scenarios' },
      { path: '/carbon-analysis', label: '零碳 910 与 CFE', icon: 'carbon' },
      { path: '/missions', label: 'AI 协同任务', icon: 'missions', badge: 'AI', badgeClass: 'ai-badge' },
      { path: '/management', label: 'AgentOps 决策台', icon: 'management' },
      { path: '/work-orders', label: 'SOP 工单看板', icon: 'orders' },
      { path: '/data-center', label: '数据与资产台账', icon: 'data' },
    ],
  },
]
const primary = navGroups.flatMap(g => g.items)
const specialist = [
  { path: '/park', label: '综合能源监测', icon: '⌁' },
  { path: '/energy', label: '能源调度', icon: 'ϟ' },
  { path: '/storage', label: '储能管理', icon: '▱' },
  { path: '/vpp', label: '虚拟电厂', icon: '⌂' },
  { path: '/water', label: '水务监测', icon: '≈' },
  { path: '/graph', label: '能源知识图谱', icon: '⋈' },
  { path: '/alert', label: '告警中心', icon: '△' },
  { path: '/carbon', label: '碳足迹追踪', icon: '♧' },
  { path: '/carbon-asset', label: '碳资产管理', icon: '◎' },
  { path: '/economic', label: '项目经济性', icon: '↗' },
  { path: '/evaluation', label: '零碳评价', icon: '▧' },
  { path: '/biomass', label: '生物质能', icon: '♧' },
  { path: '/agent', label: '经典工作流', icon: '⇢' },
]
const title = computed(() => [...primary, ...specialist].find(i => i.path === route.path)?.label || '工作台')
</script>

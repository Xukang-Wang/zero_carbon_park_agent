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
            :class="['nav-link', { active: isNavActive(item) }]"
          >
            <AppIcon :name="item.icon" :size="16" class="nav-svg-icon" />
            <span class="nav-text">{{ item.label }}</span>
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
    <ClosedLoopRibbon />
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import AICopilotDrawer from './components/AICopilotDrawer.vue'
import ClosedLoopRibbon from './components/ClosedLoopRibbon.vue'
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
    title: '第一幕：2.5D 零碳园区综合数字孪生与巡航机器人',
    narration: '统筹能源侧（源网荷储）、碳管理侧、资产市场侧与服务运营侧，实时映射七大物理域与多物理场能量/余热/氢水管网。',
  },
  {
    path: '/panorama',
    event: 'trace-graph',
    title: '第二幕：能碳桑基流、16 节点图谱与 6 母线 DC-OPF 潮流',
    narration: '透视全园区每一度绿电流向与多跳因果血缘，实时拖动负荷与支路热限额触发阻塞并观察母线 LMP 分化。',
  },
  {
    path: '/forecast-lab',
    event: 'show-forecast',
    title: '第三幕：GBR-CQR 气象概率预测与 EKF/FFT 信号诊断',
    narration: '以严格时间因果三段分割对比三类预测模型（CRPS/Pinball/覆盖率），并用 EKF 与希尔伯特包络谱早期检出电芯与轴承故障。',
  },
  {
    path: '/scenarios',
    event: 'run-pareto',
    title: '第四幕：HiGHS MILP 启停、两阶段随机 CVaR 与 AIDC 算电沙盘',
    narration: '从 LP-MPC 帕累托前沿跃迁至 0/1 离散电解槽启停 MILP 与 5 情景风险厌恶 CVaR 调度，联合评估智算 DVFS 与液冷余热。',
  },
  {
    path: '/direct-green',
    event: 'show-910',
    title: '第五幕：650/1192 绿电直连红线、CBAM 碳税与 910 号文核验',
    narration: '动态校核自发自用 ≥60% 与反送 ≤20% 红线，追踪储能混充绿电纯度稀释，量化欧盟 CBAM 碳税节省与 910 等价值合规。',
  },
  {
    path: '/market-finance',
    event: 'show-finance',
    title: '第六幕：30 天现货/CfD 量化回测与 SPV 工程金融可融资性',
    narration: '杜绝同容量重复算账的 DA/RT 现货回测，叠加 WACC、15 年现金流瀑布、P50/P90 DSCR 红线与 IRR 敏感性热力矩阵。',
  },
  {
    path: '/frontier',
    event: 'show-frontier',
    title: '第七幕：构网 GFM、软开关 SOP 与三方 Agent 对抗博弈',
    narration: '实时体验弱电网构网惯量穿越、SOP 三馈线电压治理、电芯微短路 PINN 预警与三方对抗仲裁一键派发闭环工单。',
  },
  {
    path: '/closed-loop',
    event: 'show-closed-loop',
    title: '第八幕：AgentOps 六维评测与 HITL 影子生效闭环治理',
    narration: '将异常捕获、AI 研判、沙盘零越限核验与 HITL 审批串为不可篡改闭环，审批后即时激活数字孪生影子策略叠加层。',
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
    title: '能源侧 · 源网荷储',
    items: [
      { path: '/', label: '园区数字孪生', icon: 'overview', badge: '2.5D', badgeClass: 'cyan-badge' },
      { path: '/panorama', label: '能流与直流潮流', icon: 'panorama', badge: 'OPF', badgeClass: 'ai-badge' },
      { path: '/frontier', label: '构网与储能前沿', icon: 'bolt', badge: 'LAB', badgeClass: '' },
    ],
  },
  {
    title: '碳管理侧 · 零碳直连',
    items: [
      { path: '/direct-green', label: '绿电直连与零碳', icon: 'carbon', badge: '650', badgeClass: 'ai-badge' },
      { path: '/scenarios', label: '运筹与算电沙盘', icon: 'scenarios', badge: 'OR', badgeClass: '' },
    ],
  },
  {
    title: '资产市场侧 · 数据金融',
    items: [
      { path: '/forecast-lab', label: '预测诊断与数据', icon: 'cpu', badge: 'CQR', badgeClass: 'cyan-badge', aliases: ['/data-center'] },
      { path: '/market-finance', label: '现货与工程金融', icon: 'coin', badge: 'IRR', badgeClass: 'cyan-badge' },
    ],
  },
  {
    title: '服务运营侧 · AI 闭环',
    items: [
      { path: '/closed-loop', label: 'AI 协同与闭环', icon: 'agents', badge: 'AI', badgeClass: 'ai-badge', aliases: ['/agents', '/missions', '/work-orders', '/management'] },
    ],
  },
]
const isNavActive = item => route.path === item.path || (item.aliases || []).includes(route.path)
const primary = [
  ...navGroups.flatMap(g => g.items),
  { path: '/agents', label: '7-Agent 协同与自愈', icon: 'agents' },
  { path: '/missions', label: 'AI 协同任务中心', icon: 'missions' },
  { path: '/data-center', label: '物理数据与台账', icon: 'data' },
  { path: '/carbon-analysis', label: '零碳 910 与 CFE', icon: 'carbon' },
  { path: '/work-orders', label: 'SOP 工单看板', icon: 'orders' },
  { path: '/management', label: 'AgentOps 决策台', icon: 'management' },
]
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

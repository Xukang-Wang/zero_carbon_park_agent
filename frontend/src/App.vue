<template>
  <div :class="['app-shell', { 'presentation-mode': presentation }]">
    <aside class="app-sidebar">
      <router-link to="/" class="brand"><span class="brand-symbol">◈</span><span>青屿 · ZERO<span class="brand-caption">CARBON INTELLIGENCE</span></span></router-link>
      <div class="workspace-label">园区智能运营平台 <span>V3.0</span></div>
      <nav aria-label="主导航">
        <p class="nav-section">工作空间</p>
        <router-link v-for="item in primary" :key="item.path" :to="item.path" :aria-label="item.label" :title="item.label" :class="['nav-link', { active: route.path === item.path }]" ><span class="nav-icon">{{ item.icon }}</span>{{ item.label }}<span v-if="item.path === '/agents'" class="nav-count">07</span></router-link>
        <p class="nav-section">专业应用 {{ localMode ? '· 完整模式可用' : '' }}</p>
        <router-link v-for="item in (localMode ? [] : specialist)" :key="item.path" :to="item.path" :aria-label="item.label" :title="item.label" :class="['nav-link', { active: route.path === item.path }]" ><span class="nav-icon">{{ item.icon }}</span>{{ item.label }}</router-link>
      </nav>
      <div class="sidebar-bottom"><span class="status-dot"></span> 本地模拟环境 <span class="small-muted">DEMO</span><p>让每一度能源，都有迹可循。</p></div>
    </aside>
    <div class="app-body">
      <header class="app-topbar"><div><span class="small-muted">WORKSPACE</span><span class="breadcrumb">青屿示范园区 <span>/</span> {{ title }}</span></div><div class="topbar-right"><button class="text-button" :aria-pressed="presentation" @click="presentation = !presentation">{{ presentation ? '退出演示' : '演示模式' }}</button><span class="demo-chip">{{ localMode ? '本地轻量版' : '模拟数据' }}</span><span class="user-avatar">QY</span></div></header>
      <main class="app-main"><div v-if="localMode && !primary.some(item => item.path === route.path)" class="panel"><h2>专业应用需要完整模式</h2><p class="body-copy">请安装 requirements.txt 并运行 python run.py run，或返回本地工作台。</p><router-link to="/" class="button secondary">返回园区总览</router-link></div><router-view v-else /></main>
    </div>
  </div>
</template>
<script setup>
import { computed, ref, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import './styles/operations.css'
const route = useRoute()
const presentation = ref(false), localMode = ref(false)
const escapePresentation = event => { if (event.key === 'Escape') presentation.value = false }
onMounted(async () => { window.addEventListener('keydown', escapePresentation); try { const response = await fetch('/api/v1/health'); if (response.ok) localMode.value = (await response.json()).mode === 'local' } catch { /* Page-level requests show connection errors. */ } })
onBeforeUnmount(() => window.removeEventListener('keydown', escapePresentation))
const primary = [{ path: '/missions', label: 'AI 任务中心', icon: '✧' }, { path: '/management', label: '经营决策台', icon: '▥' }, { path: '/', label: '园区总览', icon: '◫' }, { path: '/agents', label: 'Agent 协作中心', icon: '⌘' }, { path: '/scenarios', label: '策略推演', icon: '◇' }, { path: '/carbon-analysis', label: '碳与资源分析', icon: '◌' }, { path: '/work-orders', label: '运行处置', icon: '✓' }, { path: '/data-center', label: '数据与资产', icon: '▤' }]
const specialist = [{ path: '/park', label: '综合能源监测', icon: '⌁' }, { path: '/energy', label: '能源调度', icon: 'ϟ' }, { path: '/storage', label: '储能管理', icon: '▱' }, { path: '/vpp', label: '虚拟电厂', icon: '⌂' }, { path: '/water', label: '水务监测', icon: '≈' }, { path: '/graph', label: '能源知识图谱', icon: '⋈' }, { path: '/alert', label: '告警中心', icon: '△' }, { path: '/carbon', label: '碳足迹追踪', icon: '♧' }, { path: '/carbon-asset', label: '碳资产管理', icon: '◎' }, { path: '/economic', label: '项目经济性', icon: '↗' }, { path: '/evaluation', label: '零碳评价', icon: '▧' }, { path: '/biomass', label: '生物质能', icon: '♧' }, { path: '/agent', label: '经典工作流', icon: '⇢' }]
const title = computed(() => [...primary, ...specialist].find(i => i.path === route.path)?.label || '工作台')
</script>

<template>
  <div class="operations-page">
    <section class="page-heading">
      <div>
        <div class="eyebrow">ZERO CARBON PARK / {{ page.code }}</div>
        <h1>{{ page.title }}<span class="heading-dot">.</span></h1>
        <p>{{ page.description }}</p>
      </div>
      <div class="page-actions">
        <label class="date-control">
          数据日期
          <select v-model="day" :disabled="loading || busy" @change="changeDate">
            <option v-for="date in data?.dates || []" :key="date">{{ date }}</option>
          </select>
        </label>
        <button class="button secondary" :disabled="!data || loading" @click="exportData">↓ 导出数据</button>
      </div>
    </section>

    <div v-if="error" class="error-banner" role="alert">
      {{ error }}
      <button class="button secondary" @click="load">重新加载</button>
    </div>
    <div v-if="loading" class="loading-panel" role="status">正在校验数据并计算园区能碳指标…</div>

    <template v-if="data && !loading">
      <div class="context-strip">
        <span><i class="status-dot"></i> AI-Native 零碳园区 OS · 90天物理气象库 / CQR / MILP·CVaR / DC-OPF / 650直连 / WACC金融</span>
        <span>{{ data.period.start.slice(0, 10) }} — {{ data.period.end.slice(0, 10) }} · Asia/Shanghai</span>
        <span>数据指纹 {{ data.fingerprint }} · 校验{{ data.quality.valid ? '通过 ✓' : '异常' }}</span>
      </div>

      <!-- 5 Typical Physical Weather Scenario Quick-Switch Strip -->
      <div v-if="data.scenario_days?.length" class="scenario-quick-bar" aria-label="典型气象工况日一键切换">
        <span class="sq-label">典型工况日快选：</span>
        <button
          v-for="sc in data.scenario_days"
          :key="sc.code"
          :class="['sq-chip', { active: day === sc.day }]"
          :title="sc.description"
          @click="pickScenarioDay(sc.day)"
        >
          <span>{{ scenarioEmoji(sc.icon) }} {{ sc.label }}</span>
          <small>{{ sc.highlight_metric }}</small>
        </button>
      </div>

      <!-- ==================== OVERVIEW ==================== -->
      <template v-if="section === 'overview'">
        <!-- TOP HERO: 2.5D Digital Twin + Telemetry Gauges Right Below Title -->
        <div class="overview-grid hero-twin-top">
          <article class="panel energy-panel">
            <div class="panel-heading">
              <div>
                <span class="eyebrow">2.5D DIGITAL TWIN · REAL-TIME POWER FLOW</span>
                <h2>青屿园区 · 源网荷储动态数字孪生</h2>
              </div>
              <div class="twin-controls-inline">
                <span class="pill">快照 / {{ current.timestamp?.slice(11, 16) }}</span>
                <button class="button secondary compact-btn" @click="toggleTime">{{ timePlaying ? 'Ⅱ 暂停推演' : '▷ 24h 动态演示' }}</button>
              </div>
            </div>

            <ParkDigitalTwin
              :snapshot="current"
              :series="data.series"
              :assumptions="data.assumptions"
              :bms-health="data.bms_health"
              :aidc-synergy="data.aidc_synergy"
              :weather-summary="data.weather_summary"
              :active-shadow="activeShadow || data.active_shadow"
              @ask-ai="askAi"
              @select-hour="hour = $event"
            />

            <div class="snapshot-slider">
              <span>00:00</span>
              <input aria-label="选择能源快照小时" type="range" min="0" :max="data.series.length - 1" v-model.number="hour" />
              <span>{{ current.timestamp?.slice(11, 16) }}</span>
              <span class="small-muted">点击园区节点查看物理详情</span>
            </div>
            <div class="energy-footer">
              <span>功率平衡偏差 <b>{{ number(Math.abs(current.balance_error_kw), 3) }} kW</b></span>
              <span>储能 SOC <b>{{ number(current.soc, 1) }}%</b></span>
              <span>光伏 <b>{{ number(current.pv_kw, 0) }} kW</b></span>
              <span>风电 <b>{{ number(current.wind_kw, 0) }} kW</b></span>
            </div>
          </article>

          <article class="panel insight-panel">
            <div class="panel-heading">
              <div><span class="eyebrow">AI TELEMETRY & GAUGES</span><h2>能碳环形态势与洞察</h2></div>
              <span class="live-dot"></span>
            </div>

            <!-- Dual Animated Radial Gauges -->
            <div class="dual-gauges">
              <div class="gauge-tile">
                <RadialGauge
                  :percent="animSelfConsumption"
                  :display-value="number(animSelfConsumption, 0)"
                  unit="就地消纳%"
                  color-start="#63f0b8"
                  color-end="#b8f578"
                />
                <span>新能源消纳</span>
              </div>
              <div class="gauge-tile">
                <RadialGauge
                  :percent="data.national_zero_carbon?.cfe_24_7_pct || 0"
                  :display-value="number(data.national_zero_carbon?.cfe_24_7_pct || 0, 0)"
                  unit="24/7 CFE%"
                  color-start="#5ee0f5"
                  color-end="#8ef5b4"
                />
                <span>小时绿电匹配</span>
              </div>
            </div>

            <!-- Compact Visual Telemetry Pills (BMS + 910 + AIDC) -->
            <div class="mini-telemetry-row">
              <div class="mini-tel-pill">
                <AppIcon name="shield" :size="14" />
                <div><small>910 等价值强度</small><b>{{ number(data.national_zero_carbon?.core_indicator?.value_tco2_tce, 3) }} tCO₂/tce</b></div>
              </div>
              <div class="mini-tel-pill cyan">
                <AppIcon name="cpu" :size="14" />
                <div><small>AIDC 算电降本</small><b>{{ number(data.aidc_synergy?.total_saving_cny, 0) }} 元/日</b></div>
              </div>
            </div>

            <div v-for="(alert, index) in data.alerts.slice(0, 2)" :key="alert.title" class="insight-item">
              <span class="insight-index">0{{ index + 1 }}</span>
              <div><h3>{{ alert.title }}</h3><p>{{ alert.detail }}</p><small>{{ alert.owner }}</small></div>
            </div>
            <router-link to="/agents" class="insight-link">启动多 Agent 机器人 SSE 协同 <span>↗</span></router-link>
            <router-link to="/scenarios" class="insight-link">进入运筹与算电沙盘 <span>↗</span></router-link>
          </article>
        </div>

        <!-- Visual-First KPI Cards with SVG Icon Badges & Gradient Sparklines -->
        <div class="kpi-grid">
          <article v-for="(card, ci) in cards" :key="card.title" class="kpi-card">
            <div class="kpi-label">
              <span>{{ card.title }}</span>
              <span class="kpi-icon-badge" :class="card.tone"><AppIcon :name="card.iconName" :size="16" /></span>
            </div>
            <div class="kpi-value">{{ card.value }}<small>{{ card.unit }}</small></div>
            <div class="kpi-foot">
              <span class="kpi-chip-note">{{ card.note }}</span>
              <svg viewBox="0 0 100 30" class="spark-svg">
                <defs>
                  <linearGradient :id="`sp-${ci}`" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stop-color="#88f5b8" stop-opacity="0.38" />
                    <stop offset="100%" stop-color="#88f5b8" stop-opacity="0" />
                  </linearGradient>
                </defs>
                <polygon :points="`0,30 ${card.spark} 100,30`" :fill="`url(#sp-${ci})`" />
                <polyline :points="card.spark" fill="none" stroke="#88f5b8" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </div>
          </article>
        </div>

        <!-- 4-Domain Business Architecture Quick-Navigation Strip -->
        <section class="domain-arch-grid" aria-label="零碳园区四大核心业务域">
          <router-link v-for="dom in domainPillars" :key="dom.code" :to="dom.route" :class="['domain-arch-card', dom.tone]">
            <div class="dac-head">
              <span class="dac-code">{{ dom.code }}</span>
              <span class="dac-arrow">进入模块 ↗</span>
            </div>
            <h3>{{ dom.title }}</h3>
            <p>{{ dom.desc }}</p>
            <div class="dac-foot">{{ dom.kpi }}</div>
          </router-link>
        </section>

        <!-- AI-Native Agent Squad Command Strip -->
        <section class="ai-squad-banner" aria-label="多智能体 AI 机器人协同矩阵">
          <div class="ai-commander">
            <AgentBotAvatar role="orchestrator" :state="timePlaying ? 'running' : 'idle'" :size="58" />
            <div class="commander-meta">
              <div class="commander-top">
                <span class="ai-live-tag"><i class="live-dot"></i> AI-NATIVE ORCHESTRATOR</span>
                <svg class="neural-wave" viewBox="0 0 120 24" aria-hidden="true">
                  <path d="M0,12 L16,12 L22,4 L28,20 L34,8 L40,15 L48,12 L68,12 L74,3 L80,21 L86,9 L92,14 L100,12 L120,12" fill="none" stroke="#76f5be" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" class="wave-line" />
                </svg>
              </div>
              <h3>青屿多智能体神经中枢</h3>
              <p>7 位专业 AI 机器人协同守护 · 点击任意机器人实时对话诊断</p>
            </div>
          </div>

          <div class="bot-squad-grid">
            <button v-for="bot in squadBots" :key="bot.id" class="squad-bot-chip" @click="askAi(bot.prompt)">
              <AgentBotAvatar :role="bot.role" :state="timePlaying ? 'running' : 'idle'" :size="36" :floating="false" />
              <div>
                <b>{{ bot.name }}</b>
                <span>{{ bot.metric }}</span>
              </div>
            </button>
          </div>
        </section>

        <div class="bottom-grid">
          <article class="panel">
            <div class="panel-heading">
              <div><span class="eyebrow">SUPPLY & DEMAND</span><h2>日内源荷曲线</h2></div>
              <span class="small-muted">功率 / kW</span>
            </div>
            <OperationsChart :option="energyChart" label="日内光伏风电负荷与购电曲线" />
          </article>
          <article class="panel mini-agents">
            <div class="panel-heading">
              <div><span class="eyebrow">COLLABORATIVE INTELLIGENCE</span><h2>多智能体协作网络</h2></div>
              <router-link to="/agents" class="text-button">进入中心 ↗</router-link>
            </div>
            <AgentNetwork :nodes="graph.nodes" :edges="graph.edges" :states="states" :latencies="nodeLatencies" :reflexion-active="reflexionActive" @select="openAgent" />
            <div class="agent-summary">
              <span><b>{{ graph.nodes.length }}</b> 专业 Agent</span>
              <span><b>{{ graph.edges.length }}</b> DAG 依赖</span>
              <span>SSE 流式 · A2A Reflexion</span>
            </div>
          </article>
        </div>
      </template>

      <!-- ==================== PANORAMA COCKPIT ==================== -->
      <template v-else-if="section === 'panorama'">
        <PanoramaCockpit :day="day" @ask-ai="askAi" />
      </template>

      <!-- ==================== FORECAST & SIGNAL DIAGNOSTICS (+ DATA HUB SUB-TABS) ==================== -->
      <template v-else-if="section === 'forecast'">
        <div class="subtab-bar" role="tablist">
          <router-link to="/forecast-lab" class="subtab-btn active">概率预测与设备信号诊断</router-link>
          <router-link to="/data-center" class="subtab-btn">90 天物理数据底座与资产台账</router-link>
        </div>
        <ForecastDiagnosticsLab :day="day" />
      </template>

      <!-- ==================== DIRECT GREEN 650/1192 + CBAM + 910 ==================== -->
      <template v-else-if="section === 'direct-green'">
        <DirectGreenCompliance :day="day" :national910="data.national_zero_carbon" />
      </template>

      <!-- ==================== SPOT MARKET & PROJECT FINANCE ==================== -->
      <template v-else-if="section === 'market-finance'">
        <MarketFinanceStudio :day="day" />
      </template>

      <!-- ==================== FRONTIER GRID & BESS LAB ==================== -->
      <template v-else-if="section === 'frontier'">
        <FrontierLab :day="day" />
      </template>

      <!-- ==================== CLOSED-LOOP GOVERNANCE & AGENTOPS (+ AI OPS SUB-TABS) ==================== -->
      <template v-else-if="section === 'closed-loop'">
        <div class="subtab-bar" role="tablist">
          <router-link to="/closed-loop" class="subtab-btn active">闭环工单与 AgentOps 评测</router-link>
          <router-link to="/agents" class="subtab-btn">7-Agent SSE 协同与反思自愈</router-link>
          <router-link to="/missions" class="subtab-btn">AI 协同任务中心</router-link>
        </div>
        <ClosedLoopGovernance :day="day" :alerts="data.alerts" />
      </template>

      <!-- ==================== WORK ORDERS ==================== -->
      <template v-else-if="section === 'work-orders'">
        <div class="subtab-bar" role="tablist">
          <router-link to="/closed-loop" class="subtab-btn">闭环工单与 AgentOps 评测</router-link>
          <router-link to="/agents" class="subtab-btn">7-Agent SSE 协同与反思自愈</router-link>
          <router-link to="/missions" class="subtab-btn">AI 协同任务中心</router-link>
        </div>
        <WorkOrderBoard :day="day" :alerts="data.alerts" />
      </template>

      <!-- ==================== AGENT STUDIO ==================== -->
      <template v-else-if="section === 'agents'">
        <div class="subtab-bar" role="tablist">
          <router-link to="/closed-loop" class="subtab-btn">闭环工单与 AgentOps 评测</router-link>
          <router-link to="/agents" class="subtab-btn active">7-Agent SSE 协同与反思自愈</router-link>
          <router-link to="/missions" class="subtab-btn">AI 协同任务中心</router-link>
        </div>
        <div class="agent-toolbar">
          <div>
            <span class="pill">DAG 依赖 + SSE 流式推送</span>
            <span class="small-muted">并行计算 · Conformal UQ 置信带 · Risk Critic 反思闭环</span>
          </div>
          <div>
            <label class="reflex-toggle">
              <input type="checkbox" v-model="reflexionEnabled" :disabled="busy" />
              <span>A2A Reflexion 自愈</span>
            </label>
            <select v-model="strategy" aria-label="工作流策略" :disabled="busy">
              <option value="balanced">综合平衡 (启发式)</option>
              <option value="economic">经济优先 (启发式)</option>
              <option value="carbon">低碳优先 (启发式)</option>
              <option value="optimal">LP-MPC 全局最优 (HiGHS)</option>
              <option value="robust">不确定性鲁棒 LP-MPC (P90裕度)</option>
            </select>
            <button class="button primary" :disabled="busy" @click="startRun">
              {{ busy ? 'SSE 协同推演中…' : '▷ 启动 SSE 协同分析' }}
            </button>
          </div>
        </div>

        <article class="panel network-panel">
          <div class="panel-heading">
            <div><span class="eyebrow">AGENT ORCHESTRATION · LIVE TELEMETRY</span><h2>从数据到决策的多智能体协作链</h2></div>
            <div class="replay-controls">
              <span class="small-muted">{{ streaming ? 'SSE 实时事件流接收中…' : replaying ? '执行轨迹动态回放中' : run ? '已完成真实计算与持久化' : '等待启动协同分析' }}</span>
              <button v-if="run && !streaming" class="button secondary" @click="toggleReplay">{{ replaying ? '暂停回放' : '回放流程' }}</button>
            </div>
          </div>
          <AgentNetwork
            :nodes="graph.nodes"
            :edges="graph.edges"
            :states="states"
            :latencies="nodeLatencies"
            :reflexion-active="reflexionActive"
            :selected="selectedAgent"
            @select="selectedAgent = $event"
          />
          <div class="network-legend">
            <span>○ 等待依赖</span>
            <span>◉ 实时计算中</span>
            <span class="green">● 证据就绪</span>
            <span class="amber">↺ A2A Reflexion 自愈</span>
            <span>点击节点查看输入与输出</span>
          </div>
          <div class="guardrail-strip">
            <div class="guardrail-card"><span>GATE 01</span><b>Schema 与物理量纲校核</b><small>kW / kWh / SOC 100% 合规</small></div>
            <div class="guardrail-card"><span>GATE 02</span><b>物理守恒与并网边界护栏</b><small>{{ run ? (run.outputs.risk?.passed ? '零越限 · 全部通过' : '已拦截越界方案') : '等待验证' }}</small></div>
            <div class="guardrail-card"><span>GATE 03</span><b>影子模式安全隔离 (HITL)</b><small>只读分析 · 禁止直写 PLC/SCADA</small></div>
          </div>
        </article>

        <!-- Conformal Prediction Uncertainty Band Chart -->
        <article v-if="run?.outputs?.forecast?.records?.length" class="panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">CONFORMAL PREDICTION · UNCERTAINTY QUANTIFICATION</span>
              <h2>负荷预测与 80% 共形预测置信区间 (P10–P90)</h2>
            </div>
            <div class="twin-controls-inline">
              <span class="pill">MAPE {{ number(run.outputs.forecast.load_mape, 2) }}%</span>
              <span v-if="run.outputs.forecast.conformal" class="pill">
                实际覆盖率 {{ number(run.outputs.forecast.conformal.empirical_coverage_pct, 1) }}% · 带宽 ±{{ number(run.outputs.forecast.conformal.load_band_half_width_kw, 0) }} kW
              </span>
            </div>
          </div>
          <OperationsChart :option="conformalChart" label="负荷预测均值与共形预测置信区间" />
        </article>

        <div class="bottom-grid">
          <article class="panel">
            <div class="panel-heading">
              <div class="evidence-bot-head">
                <AgentBotAvatar :role="selectedAgent" :state="states[selectedAgent] || 'idle'" :size="40" :floating="false" />
                <div>
                  <h2>{{ selectedNode?.name || 'Agent' }}机器人 · 证据面板</h2>
                  <span class="small-muted">{{ selectedNode?.role }}</span>
                </div>
              </div>
              <span class="pill">{{ selectedAgent }}</span>
            </div>
            <div class="dependency-list" style="margin-top:14px">输入依赖：{{ selectedNode?.depends.map(id => agentName(id)).join(' / ') || '原始小时数据' }}</div>
            <template v-if="run?.outputs[selectedAgent]">
              <div v-if="evidenceCards.length" class="evidence-kpi-strip">
                <div v-for="ec in evidenceCards" :key="ec.label" class="ev-kpi-box">
                  <span>{{ ec.label }}</span>
                  <b>{{ ec.value }}</b>
                </div>
              </div>
              <details class="raw-evidence-details">
                <summary>展开原始 JSON 签名证据载荷</summary>
                <pre class="evidence-output">{{ evidence }}</pre>
              </details>
            </template>
            <div v-else class="empty-state">点击上方「启动 SSE 协同分析」，实时流式捕获各机器人计算证据。</div>
          </article>
          <article class="panel">
            <div class="panel-heading">
              <h2>执行轨迹</h2>
              <span class="small-muted">{{ run ? number(run.duration_ms, 1) + ' ms 实际计算' : '尚未运行' }}</span>
            </div>
            <div class="event-list">
              <div v-for="(event, index) in visibleEvents" :key="index" class="event-row">
                <span class="event-time">{{ number(event.elapsed_ms, 1) }} ms</span>
                <span :class="['event-marker', event.status]"></span>
                <div>
                  <b>{{ agentName(event.agent) }} · {{ eventStatusText(event.status) }}</b>
                  <p>{{ event.message }}</p>
                </div>
              </div>
              <div v-if="!visibleEvents.length" class="empty-state">每次运行保存时间戳、依赖、反思谈判记录与数据指纹。</div>
            </div>
          </article>
        </div>

        <article v-if="run" class="panel report-panel">
          <span class="eyebrow">DECISION BRIEF / {{ statusText(run.status) }} {{ run.reflexion_triggered ? '· REFLEXION OPTIMIZED' : '' }}</span>
          <h2>{{ run.outputs.report?.title || '执行未完成' }}</h2>
          <p>运行日期 {{ run.day }} · 策略 {{ run.outputs.dispatch?.strategy || run.strategy }} · 数据指纹 {{ run.source_fingerprint }}</p>
          <p>{{ run.outputs.report?.text || run.error }}</p>
          <div class="twin-controls-inline">
            <button class="button secondary" @click="downloadRun">↓ 导出完整运行记录</button>
            <button class="button primary" @click="askAi(`请结合本次 ${run.day} 协同分析结果与 910 号文标准，对比 LP-MPC 与鲁棒优化并给出园区运营建议`)">✨ AI 副驾驶深度解读</button>
          </div>
        </article>

        <article class="panel">
          <div class="panel-heading"><h2>最近运行</h2><span class="small-muted">本地持久化 · 最近 20 条</span></div>
          <div v-if="!runs.length" class="empty-state">暂无运行记录</div>
          <button v-for="item in runs" :key="item.id" class="history-row" @click="restoreRun(item.id)">
            <code>{{ item.id.slice(0, 12) }}</code>
            <span>{{ new Date(item.created_at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</span>
            <span>{{ statusText(item.status) }}</span>
            <span>查看 →</span>
          </button>
        </article>
      </template>

      <!-- ==================== STRATEGY LAB & PARETO FRONTIER ==================== -->
      <template v-else-if="section === 'scenarios'">
        <div class="scenario-grid">
          <article class="panel scenario-controls">
            <span class="eyebrow">SCENARIO & LP-MPC LAB</span>
            <h2>把假设，变成全局最优解</h2>
            <p class="body-copy">对比启发式规则与 HiGHS 线性规划 (LP-MPC) 在相同源荷边界下的成本、碳排与接入可行性。</p>
            <label class="field-label">
              调度算法 / 目标
              <select v-model="scenarioForm.strategy">
                <option value="optimal">HiGHS LP-MPC · 全局最优求解</option>
                <option value="robust">不确定性鲁棒 LP-MPC · 8% 并网裕度</option>
                <option value="balanced">综合平衡 · 削峰与成本 (启发式)</option>
                <option value="economic">经济优先 · 峰谷套利 (启发式)</option>
                <option value="carbon">低碳优先 · 余电充电 (启发式)</option>
              </select>
            </label>
            <label v-for="field in sliders" :key="field.key" class="field-label">
              {{ field.label }}<b>{{ scenarioForm[field.key] }} {{ field.unit }}</b>
              <input type="range" v-model.number="scenarioForm[field.key]" :min="field.min" :max="field.max" :step="field.step" />
              <span class="range-label"><small>{{ field.min }}</small><small>{{ field.max }}</small></span>
            </label>
            <label v-if="scenarioForm.strategy === 'optimal' || scenarioForm.strategy === 'robust'" class="field-label">
              碳影子价格 (λ)<b>{{ scenarioForm.carbon_price_cny_t }} 元/tCO₂</b>
              <input type="range" v-model.number="scenarioForm.carbon_price_cny_t" min="0" max="4500" step="100" />
              <span class="range-label"><small>0 (纯经济)</small><small>4500 (强低碳)</small></span>
            </label>
            <button class="button primary full-width" :disabled="scenarioBusy" @click="simulate">
              {{ scenarioBusy ? 'HiGHS 约束求解中…' : '运行情景仿真 + 帕累托前沿 →' }}
            </button>
            <p class="method-note">储能功率 2 MW，充 / 放电效率各 95%，SOC 20–90%；期末恢复至 50%。LP-MPC 显式约束并网接入上限。</p>
          </article>

          <div class="scenario-main-col">
            <article class="panel">
              <div class="panel-heading">
                <div><span class="eyebrow">SCENARIO COMPARISON</span><h2>策略效果对比</h2></div>
                <span v-if="scenarioDirty" class="demo-chip">参数已变更，待重新计算</span>
                <span v-else class="pill">{{ scenario ? '仿真已完成' : '等待仿真' }}</span>
              </div>
              <template v-if="scenario">
                <div :class="['feasibility-banner', { failed: !scenario.feasibility.passed }]" role="status">
                  <b>{{ scenario.feasibility.passed ? '购电接入约束通过' : '策略不可直接采用：购电超限' }}</b>
                  <p>接入上限 {{ number(scenario.feasibility.grid_limit_kw, 0) }} kW · 超限 {{ scenario.feasibility.violations.length }} 小时</p>
                  <small>{{ scenario.feasibility.note }}</small>
                </div>
                <div class="scenario-results">
                  <div><span>电量运营成本节省</span><strong>{{ number(scenario.savings_cny, 0) }}<small>元 / 日</small></strong></div>
                  <div><span>Scope 1+2 减排</span><strong>{{ number(scenario.carbon_saving_t, 3) }}<small>tCO₂ / 日</small></strong></div>
                  <div><span>购电峰值</span><strong>{{ number(scenario.summary.peak_kw, 0) }}<small>kW</small></strong></div>
                </div>
                <OperationsChart :option="scenarioChart" label="无储能基线与策略购电曲线" />
                <div class="comparison-table">
                  <div><span>指标</span><span>无储能基线</span><span>当前策略</span></div>
                  <div v-for="metric in compareMetrics" :key="metric.key">
                    <span>{{ metric.label }}</span>
                    <b>{{ number(scenario.baseline[metric.key], metric.digits) }}</b>
                    <b>{{ number(scenario.summary[metric.key], metric.digits) }}</b>
                  </div>
                </div>
                <p class="method-note">{{ scenario.method }} 正数表示节省或减排，负数表示增加。</p>
                <div v-for="alert in scenario.alerts.filter(a => a.severity === 'warning')" :key="alert.title" class="warning-note">
                  {{ alert.title }}：{{ alert.detail }}
                </div>
              </template>
              <div v-else class="empty-state large-empty">
                <span>◇</span>
                <h3>探索园区的全局最优边界</h3>
                <p>选择 HiGHS LP-MPC 或启发式策略，点击左侧按钮同步计算 24h 调度与成本–碳排帕累托前沿。</p>
              </div>
            </article>

            <!-- Pareto Frontier Comparison Panel -->
            <article v-if="paretoData" class="panel">
              <div class="panel-heading">
                <div>
                  <span class="eyebrow">MULTI-OBJECTIVE OPTIMIZATION · PARETO FRONTIER</span>
                  <h2>成本–碳排放帕累托前沿（LP-MPC vs 启发式规则）</h2>
                </div>
                <span class="pill">{{ paretoData.frontier.length }} 个帕累托最优解</span>
              </div>
              <OperationsChart :option="paretoChart" label="成本与碳排放帕累托前沿对比图" />
              <p class="method-note">横轴为日总碳排放（tCO₂），纵轴为日运营成本（元），越靠近左下角越优。青绿曲线为 HiGHS LP-MPC 扫描不同碳影子价格得到的全局帕累托前沿，显著优于单一启发式规则点。</p>
            </article>

            <!-- AIDC Compute-Power Synergy Interactive Sandbox -->
            <article class="panel aidc-panel">
              <div class="panel-heading">
                <div>
                  <span class="eyebrow">COMPUTE-POWER SYNERGY · AIDC FLEXIBILITY</span>
                  <h2>算电协同交互沙盘（Checkpoint 平移 + GPU DVFS + 液冷余热）</h2>
                </div>
                <button class="button secondary compact-btn" :disabled="aidcBusy" @click="runAidc">
                  {{ aidcBusy ? '计算中…' : '刷新算电评估' }}
                </button>
              </div>
              <div class="aidc-sliders">
                <label>智算 IT 功率 <b>{{ aidcForm.it_load_kw }} kW</b><input type="range" v-model.number="aidcForm.it_load_kw" min="200" max="2400" step="100" @change="runAidc" /></label>
                <label>离线训练可平移比例 <b>{{ aidcForm.trainable_pct }}%</b><input type="range" v-model.number="aidcForm.trainable_pct" min="0" max="75" step="5" @change="runAidc" /></label>
                <label>峰段 GPU DVFS 降频 <b>{{ aidcForm.dvfs_cap_pct }}%</b><input type="range" v-model.number="aidcForm.dvfs_cap_pct" min="0" max="25" step="1" @change="runAidc" /></label>
              </div>
              <div v-if="aidcLive" class="scenario-results aidc-results">
                <div><span>综合日降本</span><strong>{{ number(aidcLive.total_saving_cny, 0) }}<small>元 / 日</small></strong></div>
                <div><span>综合日减碳</span><strong>{{ number(aidcLive.total_carbon_saving_kg, 0) }}<small>kgCO₂ / 日</small></strong></div>
                <div><span>峰段算力削峰</span><strong>{{ number(aidcLive.peak_shaving_kw, 0) }}<small>kW</small></strong></div>
              </div>
              <div v-if="aidcLive" class="aidc-breakdown">
                <span>Checkpoint 平移省 <b>{{ number(aidcLive.checkpoint_shift.saving_cny, 0) }} 元</b></span>
                <span>DVFS 降功耗 <b>{{ number(aidcLive.gpu_dvfs.power_cut_pct, 1) }}%</b> (吞吐影响 {{ aidcLive.gpu_dvfs.est_throughput_impact_pct }}%)</span>
                <span>液冷余热替燃气 <b>{{ number(aidcLive.liquid_heat_recovery.gas_displaced_m3, 1) }} m³/日</b></span>
              </div>
            </article>

            <!-- High-Order MILP Unit Commitment & Two-Stage Stochastic CVaR -->
            <MilpCvarPanel
              :day="day"
              :pv-scale="scenarioForm.pv_scale"
              :load-scale="scenarioForm.load_scale"
              :capacity-kwh="scenarioForm.capacity_kwh"
            />
          </div>
        </div>
      </template>

      <!-- ==================== CARBON ANALYSIS ==================== -->
      <template v-else-if="section === 'carbon'">
        <div class="agent-toolbar">
          <p class="body-copy">核算边界：园区燃气直接排放 + 外购电间接排放，内置发改环资〔2025〕910号文等价值达标核验与 24/7 CFE 小时绿电匹配。</p>
          <select v-model.number="days" aria-label="碳分析窗口" @change="load">
            <option :value="1">最近 1 天</option>
            <option :value="7">最近 7 天</option>
            <option :value="30">最近 30 天</option>
          </select>
        </div>

        <!-- National Zero-Carbon Park 910 Compliance & Equivalent vs Calorific Trap -->
        <article v-if="data.national_zero_carbon" class="panel compliance-panel">
          <div class="panel-heading">
            <div>
              <span class="eyebrow">NDRC [2025] NO. 910 · NATIONAL ZERO-CARBON AUDIT</span>
              <h2>国家级零碳园区达标核验（等价值 vs 当量值陷阱对照）</h2>
            </div>
            <span :class="['pill', data.national_zero_carbon.core_indicator.passed ? 'pass-pill' : 'warn-pill']">
              {{ data.national_zero_carbon.core_indicator.passed ? '核心指标达标 (≤0.20)' : '核心指标待提绿 (>0.20)' }}
            </span>
          </div>
          <div class="compliance-grid">
            <div class="compliance-box highlight">
              <span>国家考核口径 · 电力等价值 (0.300 kgce/kWh)</span>
              <strong>{{ number(data.national_zero_carbon.core_indicator.value_tco2_tce, 4) }} <small>tCO₂ / tce</small></strong>
              <p>综合能耗 {{ number(data.national_zero_carbon.energy_tce.equivalent_tce, 2) }} tce · 门槛 ≤ {{ data.national_zero_carbon.core_indicator.threshold_tco2_tce }}</p>
            </div>
            <div class="compliance-box trap">
              <span>常见误算陷阱 · 电力当量值 (0.1229 kgce/kWh)</span>
              <strong>{{ number(data.national_zero_carbon.core_indicator.calorific_trap_value_tco2_tce, 4) }} <small>tCO₂ / tce</small></strong>
              <p>误用当量值将导致碳强度虚高 <b>+{{ number(data.national_zero_carbon.core_indicator.trap_distortion_pct, 1) }}%</b>，极易误判超标</p>
            </div>
            <div class="compliance-box">
              <span>24/7 小时级无碳能源匹配度 (CFE)</span>
              <strong>{{ number(data.national_zero_carbon.cfe_24_7_pct, 1) }} <small>%</small></strong>
              <p>按逐小时物理同步匹配核算</p>
            </div>
          </div>

          <!-- Guiding Indicator Animated Radial Rings -->
          <div v-if="data.national_zero_carbon.guiding_indicators?.length" class="guiding-rings">
            <div v-for="gi in data.national_zero_carbon.guiding_indicators" :key="gi.name" class="guiding-ring-item">
              <RadialGauge
                :percent="gi.value"
                :display-value="number(gi.value, 0)"
                :unit="gi.unit"
                :size="70"
                :color-start="gi.passed ? '#63f0b8' : '#f2c170'"
                :color-end="gi.passed ? '#b8f578' : '#f0986e'"
              />
              <div>
                <b>{{ gi.name }}</b>
                <small>目标 ≥ {{ gi.target }}{{ gi.unit }} · {{ gi.passed ? '已达标 ✓' : '待提升' }}</small>
              </div>
            </div>
          </div>

          <!-- 24/7 Hourly CFE Heatmap Strip -->
          <div v-if="data.national_zero_carbon.hourly_cfe?.length" class="cfe-heatmap-wrap">
            <div class="cfe-heat-head">
              <span>24/7 小时级绿电同步匹配热力条（悬停查看逐小时匹配率）</span>
              <span class="small-muted">深色 = 依赖火电网电 · 亮翠绿 = 100% 绿电同步匹配</span>
            </div>
            <div class="cfe-heatmap">
              <div
                v-for="slot in data.national_zero_carbon.hourly_cfe.slice(-24)"
                :key="slot.hour"
                class="cfe-cell"
                :style="{ background: cfeColor(slot.cfe_pct) }"
                :title="`${slot.hour} · 24/7 CFE: ${slot.cfe_pct}% | 绿电+放电: ${slot.clean_kw} kW / 负荷: ${slot.load_kw} kW`"
              >
                <b>{{ Math.round(slot.cfe_pct) }}%</b>
                <span>{{ slot.hour.slice(0, 2) }}h</span>
              </div>
            </div>
          </div>
        </article>
        <div class="kpi-grid">
          <article class="kpi-card" v-for="item in carbonCards" :key="item.title">
            <div class="kpi-label">{{ item.title }}</div>
            <div class="kpi-value">{{ number(item.value, 2) }}<small>{{ item.unit }}</small></div>
            <p class="method-note">{{ item.note }}</p>
          </article>
        </div>
        <div class="bottom-grid">
          <article class="panel"><div class="panel-heading"><h2>排放结构</h2><span class="small-muted">tCO₂</span></div><OperationsChart :option="carbonDonut" label="燃气与购电排放占比" /></article>
          <article class="panel"><div class="panel-heading"><h2>每日排放趋势</h2><span class="small-muted">按所选窗口统计</span></div><OperationsChart :option="carbonTrend" label="每日碳排放趋势" /></article>
        </div>
        <article class="panel methodology">
          <span class="eyebrow">ACCOUNTING BOUNDARY</span>
          <h2>让每一个碳指标，都有清晰口径</h2>
          <div class="method-grid">
            <div><h3>Scope 1 · 直接排放</h3><p>燃气用量（m³） × {{ data.assumptions.gas_kgco2_m3 }} kgCO₂/m³ ÷ 1000。</p></div>
            <div><h3>Scope 2 · 外购电</h3><p>逐小时购电量（kWh） × {{ data.assumptions.grid_kgco2_kwh }} kgCO₂/kWh ÷ 1000。</p></div>
            <div><h3>统计边界</h3><p>不含 Scope 3、绿证抵扣与碳抵消。余电外送不抵减园区排放。未声称达到零碳认证。</p></div>
            <div><h3>可再生发电 / 用电比</h3><p>光伏与风电发电量 / 负荷用电量，上限 100%。该指标不等同于可追溯的绿电消费占比。</p></div>
          </div>
        </article>
      </template>

      <!-- ==================== DATA CENTER ==================== -->
      <template v-else>
        <div class="subtab-bar" role="tablist">
          <router-link to="/forecast-lab" class="subtab-btn">概率预测与设备信号诊断</router-link>
          <router-link to="/data-center" class="subtab-btn active">90 天物理数据底座与资产台账</router-link>
        </div>
        <div class="data-summary">
          <article class="panel">
            <span class="eyebrow">UNIFIED SQLITE WAL FOUNDATION</span>
            <h2>90 天物理气象耦合数据库</h2>
            <code>data/qingyu_park.db</code> · <code>data/operations.json</code>
            <p class="body-copy" v-if="dbStats">
              跨度 <b>{{ dbStats.start_day }} ~ {{ dbStats.end_day }}</b>（{{ dbStats.total_days }} 天 / {{ dbStats.total_hours }} 小时 · {{ dbStats.size_kb }} KB · {{ dbStats.journal_mode }} 模式）<br>
              内置气象 NWP、光伏单二极管温度修正、风机三次方曲线、分区负荷与双轨现货 LMP。
            </p>
            <div class="twin-controls-inline" style="margin:10px 0">
              <div class="fingerprint">SHA-256 / {{ data.fingerprint }}</div>
              <button class="button secondary compact-btn" :disabled="dbRebuilding" @click="rebuildDb">
                {{ dbRebuilding ? '重新生成中…' : '↻ 刷新物理数据库 (Seed 42)' }}
              </button>
            </div>
          </article>
          <article class="panel">
            <span class="eyebrow">DATA QUALITY</span>
            <h2>{{ data.quality.valid ? '全部校验通过' : '数据需要修复' }}</h2>
            <div class="quality-check" v-for="check in data.quality.checks" :key="check"><span class="green">✓</span>{{ check }}</div>
            <p class="method-note">全量 {{ data.quality.rows }} 行 · {{ data.quality.issue_count }} 个问题 · 离线数据不代表当前实时状态</p>
          </article>
        </div>
        <article class="panel">
          <div class="panel-heading"><h2>园区资产台账</h2><span class="pill">{{ data.assets.length }} 类资源</span></div>
          <div class="table-scroll">
            <table class="data-table">
              <thead><tr><th>资产编号</th><th>名称</th><th>类别</th><th>额定容量</th><th>所属区域</th><th>数据属性</th></tr></thead>
              <tbody>
                <tr v-for="asset in data.assets" :key="asset.id">
                  <td><code>{{ asset.id }}</code></td><td>{{ asset.name }}</td><td>{{ asset.type }}</td><td>{{ asset.capacity }}</td><td>{{ asset.zone }}</td><td><span class="pill">模拟资产</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </article>
        <article class="panel">
          <div class="panel-heading"><h2>小时明细</h2><span class="small-muted">{{ data.series.length }} 条 · 导出可获取完整窗口</span></div>
          <div class="table-scroll">
            <table class="data-table">
              <thead><tr><th>时间</th><th>负荷 kW</th><th>光伏 kW</th><th>风电 kW</th><th>购电 kW</th><th>SOC %</th><th>排放 kgCO₂</th></tr></thead>
              <tbody>
                <tr v-for="row in data.series" :key="row.timestamp">
                  <td>{{ row.timestamp.slice(0, 16).replace('T', ' ') }}</td>
                  <td>{{ number(row.load_kw, 1) }}</td>
                  <td>{{ number(row.pv_kw, 1) }}</td>
                  <td>{{ number(row.wind_kw, 1) }}</td>
                  <td>{{ number(row.grid_import_kw, 1) }}</td>
                  <td>{{ number(row.soc, 1) }}</td>
                  <td>{{ number(row.scope1_kg + row.scope2_kg, 1) }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </article>
      </template>

      <footer class="page-footer">
        <span>青屿 ZERO · 零碳园区与算电协同工业多智能体平台</span>
        <span>HiGHS LP-MPC / Robust UQ / 910号文核算 / ReAct + Hybrid RAG Copilot</span>
      </footer>
    </template>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import OperationsChart from '../components/OperationsChart.vue'
import AgentNetwork from '../components/AgentNetwork.vue'
import ParkDigitalTwin from '../components/ParkDigitalTwin.vue'
import PanoramaCockpit from '../components/PanoramaCockpit.vue'
import FrontierLab from '../components/FrontierLab.vue'
import WorkOrderBoard from '../components/WorkOrderBoard.vue'
import ForecastDiagnosticsLab from '../components/ForecastDiagnosticsLab.vue'
import DirectGreenCompliance from '../components/DirectGreenCompliance.vue'
import MarketFinanceStudio from '../components/MarketFinanceStudio.vue'
import ClosedLoopGovernance from '../components/ClosedLoopGovernance.vue'
import MilpCvarPanel from '../components/MilpCvarPanel.vue'
import AgentBotAvatar from '../components/AgentBotAvatar.vue'
import AppIcon from '../components/AppIcon.vue'
import RadialGauge from '../components/RadialGauge.vue'
import { useAnimatedNumber } from '../composables/useAnimatedNumber'

const route = useRoute(), router = useRouter()
const api = axios.create({ baseURL: '/api/v1/operations', timeout: 30000 })

const data = ref(null), graph = ref({ nodes: [], edges: [] }), day = ref(''), days = ref(1), loading = ref(true), error = ref(''), busy = ref(false)
const hour = ref(12), timePlaying = ref(false), run = ref(null), runs = ref([]), strategy = ref('balanced'), reflexionEnabled = ref(true)
const selectedAgent = ref('quality'), replaying = ref(false), streaming = ref(false), replayIndex = ref(0)
const liveEvents = ref([])

let timeTimer, replayTimer, drainTimer = null, streamWatchdog = null, sseSource = null, requestId = 0

const section = computed(() => ({
  '/panorama': 'panorama',
  '/forecast-lab': 'forecast',
  '/direct-green': 'direct-green',
  '/market-finance': 'market-finance',
  '/frontier': 'frontier',
  '/closed-loop': 'closed-loop',
  '/work-orders': 'work-orders',
  '/agents': 'agents',
  '/scenarios': 'scenarios',
  '/carbon-analysis': 'carbon',
  '/data-center': 'data',
})[route.path] || 'overview')
const page = computed(() => ({
  panorama: { code: 'MULTI-DOMAIN PANORAMA · DC-OPF', title: '园区全景业务、血缘图谱与直流潮流', description: '全链路能碳桑基流、16 节点多跳因果溯源、6 母线 DC-OPF 阻塞节点电价与工业水务生化监测。' },
  forecast: { code: 'PROBABILISTIC FORECAST · SIGNAL DIAGNOSTICS', title: '气象融合概率预测与设备信号诊断', description: 'GBR-CQR 分位数预测（CRPS/Pinball/覆盖率回测）、1 阶 RC-EKF 电芯估计与 FFT 轴承包络解调。' },
  'direct-green': { code: 'NDRC 650 / 1192 · 910 · CBAM', title: '绿电直连政策红线与零碳出口合规', description: '动态校核 650 号文三大红线、1192 接网容量账本、储能混充绿电纯度稀释、欧盟 CBAM 碳税与 910 号文核验。' },
  'market-finance': { code: 'SPOT MARKET BACKTEST · SPV PROJECT FINANCE', title: '电力现货量化回测与能源工程金融', description: '30 天 DA/RT 双轨现货套利与 CfD 风控回测，联合 SPV WACC、15 年现金流瀑布、P50/P90 DSCR 与 IRR 热力矩阵。' },
  frontier: { code: 'FRONTIER GRID · BESS · DEBATE LAB', title: '新型电力系统与 AI 前沿实验室', description: '构网型变流器惯量穿越、智能软开关柔性配网、五维混合储能 + PINN 热电孪生与多智能体对抗博弈仲裁。' },
  'closed-loop': { code: 'CLOSED-LOOP GOVERNANCE · AGENTOPS', title: '全链路闭环工单与 AgentOps 可观测台', description: '串联异常捕获、AI 研判、沙盘零越限核验与 HITL 影子生效叠加层，实时观测六维 AgentOps 评测雷达。' },
  'work-orders': { code: 'SOP ACTION BOARD', title: 'AI 辅助运维工单与闭环复核', description: '四阶段状态机闭环追踪，支持 AI 自动预填标准处置 SOP 与版本防冲突校核。' },
  overview: { code: 'ZERO-CARBON PARK DIGITAL TWIN', title: '零碳园区综合数字孪生总览', description: '统筹能源侧（源网荷储）、碳管理侧（910/650/CBAM）、资产市场侧（预测·诊断·金融）与服务运营侧（多 Agent 闭环）的综合运营中枢。' },
  agents: { code: 'AGENT STUDIO · SSE', title: '多智能体协同与反思闭环', description: '七位专业 Agent 机器人 SSE 实时协同，集成 Conformal 共形预测与 Risk→LP-MPC 反思自愈。' },
  scenarios: { code: 'LP / MILP / CVaR & AIDC LAB', title: '高阶运筹帕累托前沿与算电沙盘', description: '集成 HiGHS LP-MPC、0/1 离散电解槽 MILP、两阶段随机 CVaR 风险前沿与智算算电协同。' },
  carbon: { code: 'CARBON & 910 AUDIT', title: '国家级零碳核验与 24/7 CFE', description: '对照发改环资〔2025〕910号文电力等价值口径，透视逐小时绿电同步匹配度。' },
  data: { code: 'UNIFIED SQLITE DATA FOUNDATION', title: '90 天物理数据底座与资产台账', description: '核验 SQLite WAL 物理气象库、SHA-256 数据源指纹、质量门禁与园区资产台账。' },
})[section.value])

const activeShadow = ref(null)
const dbStats = ref(null)
const dbRebuilding = ref(false)
const advApi = axios.create({ baseURL: '/api/v1/advanced', timeout: 25000 })

const scenarioEmoji = icon => ({ sunny: '☀️', negative_lmp: '⚡', heatwave: '🔥', gale: '🌬️', rainy: '🌧️' }[icon] || '🌿')
function pickScenarioDay(targetDay) {
  day.value = targetDay
  changeDate()
}
async function loadDbStats() {
  try {
    const res = await advApi.get('/database/stats')
    dbStats.value = res.data
  } catch { /* ignore */ }
}
async function rebuildDb() {
  dbRebuilding.value = true
  try {
    const res = await advApi.post('/database/rebuild', { seed: 42 })
    dbStats.value = res.data.stats
    await load()
  } finally {
    dbRebuilding.value = false
  }
}
const onShadowChanged = ev => { activeShadow.value = ev.detail?.activeShadow || null }

const number = (n, digits = 1) => Number.isFinite(Number(n)) ? Number(n).toLocaleString('zh-CN', { minimumFractionDigits: digits, maximumFractionDigits: digits }) : '—'
const current = computed(() => data.value?.series[Math.min(hour.value, data.value.series.length - 1)] || {})

// Smooth animated KPI counters
const animLoad = useAnimatedNumber(() => data.value?.summary?.load_mwh || 0)
const animRenew = useAnimatedNumber(() => data.value?.summary?.renewable_ratio || 0)
const animCarbon = useAnimatedNumber(() => data.value?.summary?.carbon_t || 0)
const animSavings = useAnimatedNumber(() => data.value?.savings_cny || 0)
const animSelfConsumption = useAnimatedNumber(() => data.value?.summary?.self_consumption || 0)

function spark(key) {
  const values = data.value.series.slice(-24).map(r => r[key])
  const lo = Math.min(...values), range = Math.max(...values) - lo || 1
  return values.map((v, i) => `${i / (values.length - 1) * 100},${26 - (v - lo) / range * 23}`).join(' ')
}

const cards = computed(() => [
  { title: '园区用电量', value: number(animLoad.value, 2), unit: 'MWh', iconName: 'bolt', tone: 'tone-lime', note: '24h 电量积分', spark: spark('load_kw') },
  { title: '可再生能源占比', value: number(animRenew.value, 1), unit: '%', iconName: 'sun', tone: 'tone-cyan', note: '风光发电 / 总负荷', spark: spark('pv_kw') },
  { title: 'Scope 1+2 碳排', value: number(animCarbon.value, 2), unit: 'tCO₂', iconName: 'carbon', tone: 'tone-emerald', note: '燃气 + 外购电', spark: spark('scope2_kg') },
  { title: '储能优化节省', value: number(animSavings.value, 0), unit: '元', iconName: 'coin', tone: 'tone-amber', note: '相对无储能基线', spark: spark('cost_cny') },
])

const domainPillars = computed(() => [
  {
    code: '01 · 能源侧',
    title: '源网荷储与前沿电力',
    desc: '2.5D 七域实时平衡 · 6 母线 DC-OPF 潮流 · 构网 VSG 与软开关 SOP',
    kpi: `就地消纳 ${number(animSelfConsumption.value, 1)}% · 峰值 ${number(data.value?.summary?.peak_kw, 0)} kW`,
    route: '/panorama',
    tone: 'dom-emerald',
  },
  {
    code: '02 · 碳管理侧',
    title: '绿电直连与零碳合规',
    desc: '650/1192 直连红线 · 910 等价值核验 · 24/7 CFE 与欧盟 CBAM 碳税',
    kpi: `910 强度 ${number(data.value?.national_zero_carbon?.core_indicator?.value_tco2_tce, 3)} tCO₂/tce · CFE ${number(data.value?.national_zero_carbon?.cfe_24_7_pct, 0)}%`,
    route: '/direct-green',
    tone: 'dom-cyan',
  },
  {
    code: '03 · 资产市场侧',
    title: '预测诊断与工程金融',
    desc: 'GBR-CQR 概率预测 · EKF/FFT 运维 · 30天现货 CfD 与 SPV DSCR/IRR',
    kpi: `BMS 温升 ${number(data.value?.bms_health?.est_peak_temp_c, 1)}°C · 90 天物理时序底座`,
    route: '/market-finance',
    tone: 'dom-amber',
  },
  {
    code: '04 · 服务运营侧',
    title: 'AI 智能体闭环治理',
    desc: '7-Agent SSE 自愈 · 9 工具 ReAct 副驾驶 · HITL 影子生效与 AgentOps',
    kpi: `算电日降本 ${number(data.value?.aidc_synergy?.total_saving_cny, 0)} 元 · 3/3 物理护栏在线`,
    route: '/closed-loop',
    tone: 'dom-violet',
  },
])

const squadBots = computed(() => [
  { id: 'dispatch', role: 'dispatch', name: 'LP-MPC 调度 Bot', metric: `省 ${number(animSavings.value, 0)} 元/日`, prompt: '对比 HiGHS LP-MPC 与不确定性鲁棒优化，今天能比启发式多省多少钱？' },
  { id: 'carbon', role: 'carbon', name: '910 碳核查 Bot', metric: `${number(data.value?.national_zero_carbon?.core_indicator?.value_tco2_tce, 3)} tCO₂/tce`, prompt: '按 910 号文核验今日是否达到国家级零碳园区标准，并解释等价值与当量值差异' },
  { id: 'aidc', role: 'aidc', name: 'AIDC 算电 Bot', metric: `削峰 ${number(data.value?.aidc_synergy?.peak_shaving_kw, 0)} kW`, prompt: '评估园区 800kW 智算中心通过 Checkpoint 平移、GPU DVFS 降频和液冷余热的算电协同效益' },
  { id: 'quality', role: 'quality', name: 'BMS 传感 Bot', metric: `温升 ${number(data.value?.bms_health?.est_peak_temp_c, 1)}°C`, prompt: '诊断今日园区峰值负荷、储能 BMS 热健康状态与余电制氢潜力' },
  { id: 'risk', role: 'risk', name: '物理护栏 Bot', metric: '3/3 闸门通过', prompt: '核查当前园区并网容量裕度与多智能体三道确定性物理安全护栏运行状态' },
])

const baseChart = {
  color: ['#a2e487', '#5de5dc', '#f2cc7e', '#9da6d9'],
  backgroundColor: 'transparent',
  textStyle: { color: '#84a095', fontFamily: 'Inter, Microsoft YaHei, sans-serif' },
  tooltip: { trigger: 'axis', backgroundColor: '#10241d', borderColor: '#37614f', textStyle: { color: '#e6f2ea' }, valueFormatter: value => number(value, 2) },
  legend: { bottom: 0, textStyle: { color: '#9ab4a7', fontSize: 11 }, itemWidth: 14, itemHeight: 7 },
  grid: { top: 22, left: 55, right: 20, bottom: 55 },
  yAxis: { type: 'value', splitLine: { lineStyle: { color: '#21382e', type: 'dashed' } } },
}

function lineChart(rows, specs) {
  return {
    ...baseChart,
    xAxis: { type: 'category', boundaryGap: false, data: rows.map(r => r.timestamp.slice(11, 16)), axisLine: { lineStyle: { color: '#2c463a' } }, axisTick: { show: false } },
    series: specs.map((s, i) => ({
      name: s.name,
      type: 'line',
      showSymbol: false,
      smooth: 0.28,
      lineStyle: { width: 2, type: s.dashed ? 'dashed' : 'solid' },
      areaStyle: i === 0 ? { opacity: 0.08 } : undefined,
      data: rows.map(s.value),
    })),
  }
}

const energyChart = computed(() => lineChart(data.value.series, [
  { name: '光伏', value: r => r.pv_kw },
  { name: '风电', value: r => r.wind_kw },
  { name: '负荷', value: r => r.load_kw },
  { name: '电网购电', value: r => r.grid_import_kw, dashed: true },
]))

// Conformal Prediction 80% Confidence Band Chart
const conformalChart = computed(() => {
  const recs = run.value?.outputs?.forecast?.records || []
  const actuals = data.value?.series || []
  return {
    ...baseChart,
    color: ['#5de5dc', '#a2e487', '#f2c777'],
    xAxis: { type: 'category', boundaryGap: false, data: recs.map(r => r.timestamp.slice(11, 16)), axisLine: { lineStyle: { color: '#2c463a' } }, axisTick: { show: false } },
    series: [
      { name: 'P10 下界', type: 'line', stack: 'band', showSymbol: false, smooth: 0.25, lineStyle: { opacity: 0 }, areaStyle: { opacity: 0 }, data: recs.map(r => r.load_p10_kw ?? r.load_kw), tooltip: { show: false } },
      { name: '80% 共形置信带', type: 'line', stack: 'band', showSymbol: false, smooth: 0.25, lineStyle: { opacity: 0 }, areaStyle: { color: 'rgba(93, 229, 220, 0.18)' }, data: recs.map(r => Math.max(0, (r.load_p90_kw ?? r.load_kw) - (r.load_p10_kw ?? r.load_kw))), tooltip: { show: false } },
      { name: '预测均值 (kW)', type: 'line', showSymbol: false, smooth: 0.25, lineStyle: { width: 2.2, color: '#5de5dc' }, data: recs.map(r => r.load_kw) },
      { name: '留出日实际负荷 (kW)', type: 'line', showSymbol: false, smooth: 0.25, lineStyle: { width: 1.8, type: 'dashed', color: '#f2c777' }, data: actuals.slice(0, recs.length).map(r => r.load_kw) },
    ],
  }
})

const visibleEvents = computed(() => {
  if (streaming.value) return liveEvents.value
  return run.value?.events.slice(0, replayIndex.value) || []
})

const states = computed(() => {
  const result = {}
  for (const e of visibleEvents.value) result[e.agent] = e.status
  return result
})

const nodeLatencies = computed(() => {
  const starts = {}, out = {}
  for (const e of visibleEvents.value) {
    if (e.status === 'running') starts[e.agent] = e.elapsed_ms
    else if ((e.status === 'completed' || e.status === 'failed') && starts[e.agent] != null) {
      out[e.agent] = Math.max(0.1, Number((e.elapsed_ms - starts[e.agent]).toFixed(1)))
    }
  }
  return out
})

const reflexionActive = computed(() => visibleEvents.value.some(e => e.status === 'reflexion'))
const selectedNode = computed(() => graph.value.nodes.find(n => n.id === selectedAgent.value))
const evidence = computed(() => {
  const output = run.value?.outputs[selectedAgent.value]
  if (!output) return ''
  const { series, records, ...summary } = output
  return JSON.stringify({
    ...summary,
    ...(series ? { hourly_records: series.length, first_record: series[0] } : {}),
    ...(records ? { forecast_hours: records.length, first_record: records[0] } : {}),
  }, null, 2)
})

const evidenceCards = computed(() => {
  const out = run.value?.outputs?.[selectedAgent.value]
  if (!out) return []
  const id = selectedAgent.value
  if (id === 'quality') return [
    { label: '校验状态', value: out.valid ? '✓ 全部通过' : '✕ 存在异常' },
    { label: '检验样本数', value: `${out.rows} 小时` },
    { label: '物理异常项', value: `${out.issue_count} 项` },
  ]
  if (id === 'forecast') return [
    { label: '留出日负荷 MAPE', value: `${number(out.load_mape, 2)}%` },
    { label: '80% 共形实际覆盖率', value: `${number(out.conformal?.empirical_coverage_pct, 1)}%` },
    { label: '负荷置信半带宽', value: `±${number(out.conformal?.load_band_half_width_kw, 0)} kW` },
  ]
  if (id === 'carbon') return [
    { label: '无储能基线碳排', value: `${number(out.observed_baseline?.carbon_t, 2)} tCO₂` },
    { label: '电网排放因子', value: `${out.factors?.grid_kgco2_kwh} kg/kWh` },
    { label: '燃气排放因子', value: `${out.factors?.gas_kgco2_m3} kg/m³` },
  ]
  if (id === 'dispatch') return [
    { label: '执行求解内核', value: out.solver || out.strategy },
    { label: '调度日总成本', value: `${number(out.summary?.cost_cny, 1)} 元` },
    { label: '并网购电峰值', value: `${number(out.summary?.peak_kw, 0)} kW` },
  ]
  if (id === 'economics') return [
    { label: '相对基线净节省', value: `${number(out.savings_cny, 1)} 元/日` },
    { label: 'Scope 1+2 净减排', value: `${number(out.carbon_saving_t, 3)} tCO₂` },
    { label: '无储能基线成本', value: `${number(out.baseline?.cost_cny, 1)} 元` },
  ]
  if (id === 'risk') return [
    { label: '安全护栏结论', value: out.passed ? '✓ 5 项全通过' : '⚠ 需复核' },
    { label: '峰值购电功率', value: `${number(out.peak_import_kw, 0)} kW` },
    { label: '期末 SOC 守恒', value: out.checks?.terminal_soc ? '✓ 严格回归' : '✕ 偏离' },
  ]
  if (id === 'report') return [
    { label: '采纳状态', value: out.accepted ? '✓ 可进入人工复核' : '⚠ 拦截待调参' },
    { label: '简报标题', value: out.title || '协同报告' },
  ]
  return []
})

const agentName = id => graph.value.nodes.find(n => n.id === id)?.name || id
const statusText = status => ({ completed: '已完成', failed: '执行失败', needs_review: '需复核', running: '执行中' })[status] || status
const eventStatusText = status => ({ completed: '完成', failed: '失败', skipped: '跳过', reflexion: 'A2A 反思反馈' })[status] || '开始'

async function load() {
  const id = ++requestId
  loading.value = true
  error.value = ''
  try {
    const res = await api.get('/overview', { params: { ...(day.value ? { day: day.value } : {}), days: section.value === 'carbon' ? days.value : 1 } })
    if (id !== requestId) return
    data.value = res.data
    day.value = res.data.period.end.slice(0, 10)
    hour.value = Math.min(hour.value, res.data.series.length - 1)
    if (res.data.aidc_synergy && !aidcLive.value) aidcLive.value = res.data.aidc_synergy
  } catch (e) {
    if (id === requestId) error.value = message(e)
  } finally {
    if (id === requestId) loading.value = false
  }
}

function message(e) {
  const detail = e.response?.data?.detail
  return typeof detail === 'string' ? detail : detail ? '参数校验失败，请检查输入范围。' : '无法连接分析服务，请确认后端已在 8000 端口启动。'
}

function closeStream() {
  clearTimeout(drainTimer); drainTimer = null
  clearTimeout(streamWatchdog); streamWatchdog = null
  if (sseSource) {
    sseSource.close()
    sseSource = null
  }
  streaming.value = false
}

function changeDate() {
  clearInterval(timeTimer); timePlaying.value = false
  scenario.value = null; paretoData.value = null
  stopReplay(); closeStream(); run.value = null; liveEvents.value = []
  load()
}

function pauseWhenHidden() {
  if (document.hidden) { clearInterval(timeTimer); timePlaying.value = false; stopReplay() }
}

function toggleTime() {
  if (timePlaying.value) {
    clearInterval(timeTimer); timePlaying.value = false
  } else {
    timePlaying.value = true
    timeTimer = setInterval(() => { hour.value = (hour.value + 1) % data.value.series.length }, 850)
  }
}

function stopReplay() { clearInterval(replayTimer); replaying.value = false }
function toggleReplay() {
  if (replaying.value) return stopReplay()
  if (!run.value) return
  if (replayIndex.value >= run.value.events.length) replayIndex.value = 0
  replaying.value = true
  replayTimer = setInterval(() => {
    replayIndex.value++
    if (replayIndex.value >= run.value.events.length) stopReplay()
  }, 520)
}

async function startRun() {
  busy.value = true
  error.value = ''
  stopReplay()
  closeStream()
  liveEvents.value = []
  run.value = null

  if (typeof EventSource !== 'undefined') {
    streaming.value = true
    const params = new URLSearchParams({
      day: day.value,
      strategy: strategy.value,
      reflexion: String(reflexionEnabled.value),
    })
    const queued = []
    let finishedPayload = null

    const flushNext = () => {
      if (queued.length) {
        liveEvents.value = [...liveEvents.value, queued.shift()]
        drainTimer = setTimeout(flushNext, 300)
      } else if (finishedPayload) {
        clearTimeout(streamWatchdog); streamWatchdog = null
        run.value = finishedPayload
        replayIndex.value = finishedPayload.events.length
        streaming.value = false
        busy.value = false
        drainTimer = null
        api.get('/runs').then(r => { runs.value = r.data }).catch(() => {})
      } else {
        drainTimer = null
      }
    }

    streamWatchdog = setTimeout(() => {
      if (streaming.value && !finishedPayload) {
        closeStream()
        fallbackPostRun()
      }
    }, 20000)

    sseSource = new EventSource(`/api/v1/operations/runs/stream?${params.toString()}`)
    sseSource.addEventListener('agent_event', (ev) => {
      queued.push(JSON.parse(ev.data))
      if (!drainTimer) flushNext()
    })
    sseSource.addEventListener('run_complete', (ev) => {
      finishedPayload = JSON.parse(ev.data)
      clearTimeout(streamWatchdog); streamWatchdog = null
      sseSource?.close(); sseSource = null
      if (!drainTimer) flushNext()
    })
    sseSource.addEventListener('run_error', (ev) => {
      const payload = JSON.parse(ev.data)
      error.value = payload.detail || '协同分析执行失败'
      closeStream(); busy.value = false
    })
    sseSource.onerror = () => {
      if (streaming.value && !finishedPayload) {
        closeStream()
        fallbackPostRun()
      }
    }
    return
  }
  await fallbackPostRun()
}

async function fallbackPostRun() {
  try {
    run.value = (await api.post('/runs', { day: day.value, strategy: strategy.value, reflexion: reflexionEnabled.value })).data
    replayIndex.value = 0
    toggleReplay()
    runs.value = (await api.get('/runs')).data
  } catch (e) {
    error.value = message(e)
  } finally {
    busy.value = false
  }
}

async function restoreRun(id) {
  stopReplay(); closeStream()
  try {
    run.value = (await api.get(`/runs/${id}`)).data
    replayIndex.value = run.value.events.length
  } catch (e) {
    error.value = message(e)
  }
}

function openAgent(id) { selectedAgent.value = id; router.push('/agents') }
function askAi(prompt) { window.dispatchEvent(new CustomEvent('qingyu:ask-ai', { detail: { prompt } })) }
function cfeColor(pct) {
  const ratio = Math.max(0, Math.min(1, Number(pct) / 100))
  const r = Math.round(24 + (1 - ratio) * 26)
  const g = Math.round(52 + ratio * 150)
  const b = Math.round(48 + ratio * 94)
  return `rgba(${r}, ${g}, ${b}, ${0.38 + ratio * 0.56})`
}

// ==================== AIDC COMPUTE-POWER SYNERGY ====================
const aidcForm = ref({ it_load_kw: 800, trainable_pct: 40, dvfs_cap_pct: 15, pue: 1.2, liquid_heat_recovery: true })
const aidcLive = ref(null), aidcBusy = ref(false)
async function runAidc() {
  aidcBusy.value = true
  try {
    aidcLive.value = (await api.post('/aidc-synergy', { day: day.value, ...aidcForm.value })).data
  } catch (e) {
    error.value = message(e)
  } finally {
    aidcBusy.value = false
  }
}

// ==================== SCENARIO & PARETO ====================
const scenarioForm = ref({ strategy: 'optimal', pv_scale: 1, load_scale: 1, capacity_kwh: 5000, carbon_price_cny_t: 300 })
const scenario = ref(null), paretoData = ref(null), scenarioBusy = ref(false), lastScenario = ref('')
const scenarioDirty = computed(() => !!scenario.value && lastScenario.value !== JSON.stringify({ day: day.value, ...scenarioForm.value }))
const sliders = [
  { key: 'pv_scale', label: '光伏出力倍数', min: 0.5, max: 2, step: 0.1, unit: '×' },
  { key: 'load_scale', label: '负荷倍数', min: 0.5, max: 1.5, step: 0.1, unit: '×' },
  { key: 'capacity_kwh', label: '储能容量', min: 0, max: 20000, step: 500, unit: 'kWh' },
]
const compareMetrics = [
  { key: 'cost_cny', label: '运营成本 / 元', digits: 2 },
  { key: 'carbon_t', label: '排放 / tCO₂', digits: 3 },
  { key: 'grid_mwh', label: '购电量 / MWh', digits: 2 },
  { key: 'self_consumption', label: '就地消纳 / %', digits: 1 },
]

async function simulate() {
  scenarioBusy.value = true
  error.value = ''
  const payload = { day: day.value, ...scenarioForm.value }
  try {
    const [scenRes, parRes] = await Promise.all([
      api.post('/scenario', payload),
      api.post('/pareto', { day: day.value, pv_scale: scenarioForm.value.pv_scale, load_scale: scenarioForm.value.load_scale, capacity_kwh: scenarioForm.value.capacity_kwh }),
    ])
    if (payload.day === day.value) {
      scenario.value = scenRes.data
      paretoData.value = parRes.data
      lastScenario.value = JSON.stringify(payload)
    }
  } catch (e) {
    error.value = message(e)
  } finally {
    scenarioBusy.value = false
  }
}

const scenarioChart = computed(() => lineChart(scenario.value?.series || [], [
  { name: '无储能购电', value: r => Math.max(0, r.load_kw - r.pv_kw - r.wind_kw), dashed: true },
  { name: '策略购电', value: r => r.grid_import_kw },
]))

const paretoChart = computed(() => {
  const f = paretoData.value?.frontier || []
  const b = paretoData.value?.benchmarks || []
  return {
    backgroundColor: 'transparent',
    textStyle: { color: '#84a095', fontFamily: 'Inter, Microsoft YaHei, sans-serif' },
    tooltip: {
      trigger: 'item',
      backgroundColor: '#10241d',
      borderColor: '#37614f',
      textStyle: { color: '#e6f2ea' },
      formatter: (p) => {
        const d = p.data
        return `<b>${d.name}</b><br/>碳排放：${number(d.value[0], 3)} tCO₂<br/>运营成本：${number(d.value[1], 1)} 元`
      },
    },
    legend: { bottom: 0, textStyle: { color: '#9ab4a7', fontSize: 11 } },
    grid: { top: 24, left: 68, right: 28, bottom: 58 },
    xAxis: { type: 'value', name: '碳排放 (tCO₂)', nameLocation: 'middle', nameGap: 26, scale: true, splitLine: { lineStyle: { color: '#21382e', type: 'dashed' } } },
    yAxis: { type: 'value', name: '日成本 (元)', scale: true, splitLine: { lineStyle: { color: '#21382e', type: 'dashed' } } },
    series: [
      {
        name: 'HiGHS LP-MPC 帕累托前沿',
        type: 'line',
        smooth: 0.2,
        symbolSize: 8,
        lineStyle: { width: 2.5, color: '#63f0b8' },
        itemStyle: { color: '#63f0b8' },
        data: f.map(pt => ({ name: `LP-MPC (λ=${pt.carbon_price_cny_t} 元/t)`, value: [pt.carbon_t, pt.cost_cny] })),
      },
      {
        name: '启发式规则 / 基线',
        type: 'scatter',
        symbolSize: 13,
        itemStyle: { color: '#f2b86d', borderColor: '#fff', borderWidth: 1.5 },
        label: { show: true, position: 'top', color: '#e8d7b0', fontSize: 10, formatter: p => p.data.name },
        data: b.map(pt => ({ name: pt.label, value: [pt.carbon_t, pt.cost_cny] })),
      },
    ],
  }
})

// ==================== CARBON ====================
const carbonCards = computed(() => {
  const d = data.value.summary
  return [
    { title: 'Scope 1 · 直接排放', value: d.scope1_t, unit: 'tCO₂', note: '燃气燃烧 · 演示因子' },
    { title: 'Scope 2 · 外购电', value: d.scope2_t, unit: 'tCO₂', note: '购入电量 · 演示因子' },
    { title: '用电对应排放强度', value: d.scope2_t / d.load_mwh, unit: 'kg/kWh', note: 'Scope 2 排放 / 园区用电量' },
    { title: '中水回用占比', value: d.water_reuse, unit: '%', note: '回用水量 / 总用水量' },
  ]
})
const { yAxis: unusedAxis, grid: unusedGrid, ...pieChartBase } = baseChart
const carbonDonut = computed(() => ({
  ...pieChartBase,
  tooltip: { trigger: 'item', valueFormatter: v => number(v, 2) + ' tCO₂' },
  series: [{ type: 'pie', radius: ['52%', '73%'], center: ['50%', '45%'], label: { color: '#b3c6b7', formatter: '{b}\n{d}%' }, itemStyle: { borderColor: '#122019', borderWidth: 5 }, data: [{ name: 'Scope 1 燃气', value: data.value.summary.scope1_t }, { name: 'Scope 2 购电', value: data.value.summary.scope2_t }] }],
}))
const carbonTrend = computed(() => ({
  ...baseChart,
  xAxis: { type: 'category', data: data.value.daily.map(r => r.date.slice(5)), axisLine: { lineStyle: { color: '#2c4235' } } },
  series: [
    { name: 'Scope 1', type: 'bar', stack: 'carbon', barMaxWidth: 35, data: data.value.daily.map(r => r.scope1_t) },
    { name: 'Scope 2', type: 'bar', stack: 'carbon', barMaxWidth: 35, data: data.value.daily.map(r => r.scope2_t) },
  ],
}))

function download(content, name, type) {
  const url = URL.createObjectURL(new Blob([content], { type }))
  const a = document.createElement('a'); a.href = url; a.download = name; a.click()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}
function exportData() {
  const keys = Object.keys(data.value.series[0])
  const lines = [keys.join(','), ...data.value.series.map(r => keys.map(k => JSON.stringify(r[k])).join(','))]
  download('\ufeff' + lines.join('\r\n'), `simulated-operations-${day.value}.csv`, 'text/csv;charset=utf-8')
}
function downloadRun() { download(JSON.stringify(run.value, null, 2), `agent-run-${run.value.id}.json`, 'application/json') }

async function hydrateSectionState() {
  if (section.value === 'scenarios' && !scenario.value && !scenarioBusy.value && day.value) {
    simulate()
  }
  if (section.value === 'agents' && !run.value && !busy.value) {
    if (runs.value.length) await restoreRun(runs.value[0].id)
    else if (day.value) startRun()
  }
}

function onTourStep(ev) {
  const act = ev.detail?.action
  if (act === 'play-twin' && !timePlaying.value && data.value) toggleTime()
  if (act === 'run-agents' && !busy.value && day.value) startRun()
  if (act === 'run-pareto' && !scenario.value && !scenarioBusy.value && day.value) simulate()
}

watch(section, async () => { stopReplay(); closeStream(); clearInterval(timeTimer); timePlaying.value = false; await load(); hydrateSectionState() })
onMounted(async () => {
  document.addEventListener('visibilitychange', pauseWhenHidden)
  window.addEventListener('qingyu:tour-step', onTourStep)
  window.addEventListener('qingyu:shadow-changed', onShadowChanged)
  await load()
  loadDbStats()
  try {
    const results = await Promise.all([api.get('/agents'), api.get('/runs')])
    graph.value = results[0].data
    runs.value = results[1].data
    await hydrateSectionState()
  } catch (e) {
    error.value = message(e)
  }
})
onBeforeUnmount(() => {
  document.removeEventListener('visibilitychange', pauseWhenHidden)
  window.removeEventListener('qingyu:tour-step', onTourStep)
  window.removeEventListener('qingyu:shadow-changed', onShadowChanged)
  ++requestId
  clearInterval(timeTimer)
  stopReplay()
  closeStream()
})
</script>

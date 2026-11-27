<template>
  <!-- Floating Animated AI Robot Copilot Trigger -->
  <button
    v-if="!open"
    class="copilot-fab"
    type="button"
    aria-label="打开青屿 AI 能源副驾驶 (Ctrl+K)"
    title="打开青屿 AI 能源副驾驶 (Ctrl+K)"
    @click="open = true"
  >
    <span class="fab-ring"></span>
    <AgentBotAvatar role="orchestrator" :size="36" :floating="true" />
    <span class="fab-text">
      <span class="fab-label">青屿 AI 机器人</span>
      <span class="fab-sub">随时诊断 · 问答</span>
    </span>
  </button>

  <!-- Slide-Over Glassmorphic Copilot Drawer -->
  <transition name="drawer-slide">
    <aside v-if="open" class="copilot-drawer" role="dialog" aria-label="青屿 AI 能源副驾驶">
      <header class="copilot-head">
        <div class="copilot-head-bot">
          <AgentBotAvatar role="orchestrator" :state="busy ? 'running' : 'idle'" :size="40" :floating="false" />
          <div>
            <span class="eyebrow">AI-NATIVE COPILOT · RAG · MCP</span>
            <h3>青屿 AI 能源副驾驶</h3>
          </div>
        </div>
        <div class="copilot-head-right">
          <label class="llm-switch" :title="meta.model?.configured ? '使用配置的真实大模型做 grounded 推理' : '未配置外部 LLM，自动使用本地证据引擎'">
            <input type="checkbox" v-model="useLlm" :disabled="!meta.model?.configured" />
            <span>{{ useLlm && meta.model?.configured ? 'LLM 增强' : '本地引擎' }}</span>
          </label>
          <button class="text-button" @click="open = false">✕ 关闭</button>
        </div>
      </header>

      <div class="copilot-status-bar">
        <span><i class="status-dot"></i> {{ meta.tools?.length || 5 }} 个 MCP 领域工具</span>
        <span>{{ meta.knowledge_count || 8 }} 条国标/工程知识卡</span>
        <span>三道物理护栏 · 只读影子隔离</span>
      </div>

      <div ref="scrollBox" class="copilot-body">
        <!-- Empty / Welcome State with Animated Chief Bot -->
        <div v-if="!turns.length" class="copilot-welcome">
          <AgentBotAvatar role="orchestrator" state="idle" :size="72" :floating="true" />
          <h4>多智能体零碳园区专家已就绪</h4>
          <p>实时调用 HiGHS LP-MPC、910 号文核算与 8 张工程知识卡，三道物理护栏全程守护。</p>
          <div class="prompt-chips">
            <button v-for="prompt in meta.suggested_prompts || []" :key="prompt" class="prompt-chip" @click="ask(prompt)">
              <span>↗</span> {{ prompt }}
            </button>
          </div>
        </div>

        <!-- Conversation Turns -->
        <div v-for="(turn, idx) in turns" :key="idx" class="copilot-turn">
          <div class="turn-user">{{ turn.query }}</div>

          <!-- Live ReAct Reasoning & Tool Trace Accordion -->
          <div class="turn-trace">
            <div v-for="(st, si) in turn.steps" :key="si" class="trace-step">
              <span class="trace-dot" :class="st.stage"></span>
              <div class="trace-content">
                <div class="trace-top">
                  <b>{{ st.agent }}</b>
                  <time>{{ st.elapsed_ms }} ms</time>
                </div>
                <p>{{ st.message }}</p>

                <!-- RAG Citation Pills -->
                <div v-if="st.citations?.length" class="rag-chips">
                  <span v-for="c in st.citations" :key="c.id" class="rag-chip" :title="c.source">
                    <b>{{ c.id }}</b> {{ c.title }} <i>{{ Math.round(c.relevance * 100) }}%</i>
                  </span>
                </div>

                <!-- 3-Gate Guardrails -->
                <div v-if="st.guardrails" class="guardrail-pills">
                  <span v-for="(g, gk) in st.guardrails" :key="gk" class="guard-pill">✓ {{ g.label }}</span>
                </div>
              </div>
            </div>
            <div v-if="turn.loading" class="trace-loading">
              <i class="spinner-dot"></i> 智能体正在协同检索、求解并生成 grounded 研判…
            </div>
          </div>

          <!-- Final Grounded Answer -->
          <div v-if="turn.final" class="turn-answer">
            <div class="answer-badge-row">
              <span class="pill">{{ turn.final.mode === 'llm' ? `✨ ${turn.final.model}` : '⚡ 本地确定性证据引擎' }}</span>
              <span class="small-muted">{{ turn.final.day }} · {{ turn.final.elapsed_ms }} ms</span>
            </div>
            <p v-if="turn.final.llm_note" class="fallback-note">{{ turn.final.llm_note }}</p>
            <div class="answer-markdown" v-html="renderMd(turn.final.answer)"></div>

            <ul v-if="turn.final.recommendations?.length" class="answer-recs">
              <li v-for="(rec, ri) in turn.final.recommendations" :key="ri">{{ rec }}</li>
            </ul>

            <!-- AI-to-UI Interactive Action Buttons -->
            <div v-if="turn.final.ui_actions?.length" class="ui-action-row">
              <button v-for="act in turn.final.ui_actions" :key="act.route + act.label" class="ui-action-btn" @click="navigateAction(act)">
                {{ act.label }} <span>→</span>
              </button>
            </div>
          </div>
          <p v-if="turn.error" class="warning-note">{{ turn.error }}</p>
        </div>
      </div>

      <form class="copilot-input-bar" @submit.prevent="ask(draft)">
        <input
          v-model.trim="draft"
          type="text"
          placeholder="输入问题，例如：按910号文核验今日零碳达标，或评估AIDC算电协同…"
          :disabled="busy"
          maxlength="500"
        />
        <button v-if="busy" class="button secondary" type="button" @click="cancelAsk">⏹ 停止</button>
        <button v-else class="button primary" type="submit" :disabled="!draft">发送 ↗</button>
      </form>
    </aside>
  </transition>
</template>

<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AgentBotAvatar from './AgentBotAvatar.vue'

const router = useRouter()
const open = ref(false)
const draft = ref('')
const busy = ref(false)
const useLlm = ref(false)
const meta = ref({ tools: [], knowledge_count: 8, model: {}, suggested_prompts: [] })
const turns = ref([])
const scrollBox = ref(null)
let activeController = null

function cancelAsk() {
  if (activeController) {
    activeController.abort()
    activeController = null
  }
}

function escapeHtml(str) {
  return String(str || '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

function renderMd(text) {
  const safe = escapeHtml(text)
  return safe
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\[(KB-\d+)\]/g, '<span class="inline-kb">$1</span>')
    .replace(/^- (.+)$/gm, '<div class="md-li">• $1</div>')
    .replace(/\n/g, '<br/>')
}

async function scrollToBottom() {
  await nextTick()
  if (scrollBox.value) scrollBox.value.scrollTop = scrollBox.value.scrollHeight
}

async function ask(text) {
  const query = (text || '').trim()
  if (!query || busy.value) return
  draft.value = ''
  busy.value = true
  const turn = { query, steps: [], final: null, loading: true, error: '' }
  turns.value.push(turn)
  await scrollToBottom()

  activeController = new AbortController()
  const abortTimer = setTimeout(() => activeController?.abort(), 28000)

  try {
    const response = await fetch('/api/v1/copilot/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ query, use_llm: useLlm.value && !!meta.value.model?.configured }),
      signal: activeController.signal,
    })
    if (!response.ok || !response.body) {
      throw new Error(`服务返回 HTTP ${response.status}`)
    }
    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    while (true) {
      const { value, done } = await reader.read()
      if (done) break
      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split('\n\n')
      buffer = blocks.pop() || ''
      for (const block of blocks) {
        const lines = block.split('\n')
        const evLine = lines.find((l) => l.startsWith('event:'))
        const dataLine = lines.find((l) => l.startsWith('data:'))
        if (!evLine || !dataLine) continue
        const evName = evLine.slice(6).trim()
        const payload = JSON.parse(dataLine.slice(5).trim())
        if (evName === 'step') {
          turn.steps.push(payload)
          await scrollToBottom()
        } else if (evName === 'final_answer') {
          turn.final = payload
          turn.loading = false
          await scrollToBottom()
        } else if (evName === 'error') {
          turn.error = payload.detail || '推演异常'
          turn.loading = false
        }
      }
    }
  } catch (err) {
    turn.error = err?.name === 'AbortError'
      ? '已取消或请求超时；建议关闭「LLM 增强」使用毫秒级本地证据引擎。'
      : (err?.message || '无法连接 AI 副驾驶服务')
  } finally {
    clearTimeout(abortTimer)
    activeController = null
    turn.loading = false
    busy.value = false
    await scrollToBottom()
  }
}

function navigateAction(act) {
  if (act.route) router.push(act.route)
}

function onExternalAsk(ev) {
  open.value = true
  if (ev.detail?.prompt) ask(ev.detail.prompt)
}

function onKeyDown(ev) {
  if ((ev.ctrlKey || ev.metaKey) && ev.key.toLowerCase() === 'k') {
    ev.preventDefault()
    open.value = !open.value
  }
}

onMounted(async () => {
  window.addEventListener('qingyu:ask-ai', onExternalAsk)
  window.addEventListener('keydown', onKeyDown)
  try {
    const res = await fetch('/api/v1/copilot/meta')
    if (res.ok) {
      meta.value = await res.json()
      // Default to instant local engine so UI never stalls on slow external APIs; user can toggle LLM on anytime
      useLlm.value = false
    }
  } catch { /* ignore until user opens */ }
})

onBeforeUnmount(() => {
  cancelAsk()
  window.removeEventListener('qingyu:ask-ai', onExternalAsk)
  window.removeEventListener('keydown', onKeyDown)
})
</script>

<style scoped>
.copilot-fab {
  position: fixed;
  right: 26px;
  bottom: 24px;
  z-index: 60;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 8px 18px 8px 10px;
  border-radius: 999px;
  border: 1px solid rgba(132, 245, 190, 0.58);
  background: linear-gradient(135deg, rgba(18, 56, 46, 0.95), rgba(10, 29, 26, 0.97));
  color: #e6fff0;
  box-shadow: 0 14px 36px rgba(0, 0, 0, 0.5), 0 0 26px rgba(96, 232, 174, 0.28);
  backdrop-filter: blur(14px);
}
.copilot-fab:hover { transform: translateY(-3px) scale(1.03); border-color: #b4ffd6; }
.fab-text { display: flex; flex-direction: column; text-align: left; }
.fab-sub { font-size: 9.5px; color: #8ec9ad; margin-top: 2px; }
.copilot-head-bot { display: flex; align-items: center; gap: 11px; }
.fab-ring {
  position: absolute;
  inset: -4px;
  border-radius: 999px;
  border: 1px solid rgba(114, 240, 186, 0.35);
  animation: fabPulse 2.8s ease-out infinite;
  pointer-events: none;
}
.fab-core { font-size: 18px; color: #9effbf; line-height: 1; }
.fab-label { font-size: 12px; font-weight: 500; letter-spacing: 0.5px; }
@keyframes fabPulse {
  0% { transform: scale(1); opacity: 0.7; }
  100% { transform: scale(1.16); opacity: 0; }
}

.copilot-drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: min(490px, 96vw);
  z-index: 80;
  display: flex;
  flex-direction: column;
  background: linear-gradient(180deg, rgba(11, 27, 22, 0.97), rgba(8, 19, 16, 0.98));
  border-left: 1px solid rgba(94, 176, 138, 0.42);
  box-shadow: -18px 0 48px rgba(0, 0, 0, 0.55);
  backdrop-filter: blur(20px);
}
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform 0.26s cubic-bezier(0.22, 1, 0.36, 1), opacity 0.22s ease; }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); opacity: 0; }

.copilot-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 18px 20px 14px;
  border-bottom: 1px solid #223b31;
}
.copilot-head h3 { margin: 4px 0 0; font-size: 16px; color: #eafff2; font-weight: 500; }
.copilot-head-right { display: flex; align-items: center; gap: 12px; }
.llm-switch {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 10.5px;
  color: #b5ddc5;
  padding: 4px 9px;
  border-radius: 999px;
  border: 1px solid #355e4d;
  background: #122921;
  cursor: pointer;
}
.llm-switch input { accent-color: #7df2b6; margin: 0; }

.copilot-status-bar {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 20px;
  font-size: 10px;
  color: #88ab9a;
  background: rgba(16, 38, 30, 0.55);
  border-bottom: 1px solid #1f362c;
  flex-wrap: wrap;
}
.copilot-body {
  flex: 1;
  overflow-y: auto;
  padding: 18px 20px;
  scrollbar-width: thin;
  scrollbar-color: #365747 transparent;
}
.copilot-welcome { text-align: center; padding: 18px 6px; }
.welcome-orb {
  width: 54px;
  height: 54px;
  margin: 0 auto 14px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  font-size: 26px;
  color: #a6ffc6;
  background: radial-gradient(circle, rgba(96, 232, 174, 0.25), rgba(16, 44, 34, 0.8));
  border: 1px solid rgba(126, 240, 186, 0.45);
  box-shadow: 0 0 28px rgba(84, 224, 168, 0.22);
}
.copilot-welcome h4 { margin: 0 0 8px; font-size: 14px; color: #e6f8ec; font-weight: 500; }
.copilot-welcome p { margin: 0 0 18px; font-size: 11.5px; line-height: 1.75; color: #8fb09e; }
.prompt-chips { display: flex; flex-direction: column; gap: 9px; text-align: left; }
.prompt-chip {
  padding: 10px 13px;
  border-radius: 9px;
  border: 1px solid #2b4d3e;
  background: rgba(18, 40, 32, 0.72);
  color: #cde7d6;
  font-size: 11.5px;
  line-height: 1.55;
  text-align: left;
  transition: border-color 0.18s, background 0.18s;
}
.prompt-chip:hover { border-color: #7ee8b6; background: rgba(26, 58, 46, 0.88); }
.prompt-chip span { color: #8af2bc; margin-right: 6px; }

.copilot-turn { margin-bottom: 22px; }
.turn-user {
  margin-left: auto;
  max-width: 88%;
  padding: 10px 14px;
  border-radius: 12px 12px 2px 12px;
  background: linear-gradient(135deg, #244a38, #1a372a);
  border: 1px solid #3f7359;
  color: #eefff4;
  font-size: 12px;
  line-height: 1.65;
  margin-bottom: 12px;
}
.turn-trace {
  border-left: 2px solid #2a4d3f;
  margin-left: 8px;
  padding-left: 14px;
  margin-bottom: 12px;
}
.trace-step { position: relative; padding: 6px 0 10px; }
.trace-dot {
  position: absolute;
  left: -20px;
  top: 10px;
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: #6ee8b8;
  box-shadow: 0 0 8px rgba(110, 232, 184, 0.6);
}
.trace-dot.rag_retrieval { background: #64d8f2; }
.trace-dot.guardrail_check { background: #a8f582; }
.trace-top { display: flex; justify-content: space-between; font-size: 11px; color: #c7e6d4; }
.trace-top time { font-family: monospace; font-size: 9.5px; color: #759a88; }
.trace-content p { margin: 4px 0 0; font-size: 10.5px; color: #91b0a0; line-height: 1.6; }

.rag-chips, .guardrail-pills { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px; }
.rag-chip {
  font-size: 9.5px;
  padding: 3px 8px;
  border-radius: 5px;
  background: rgba(24, 62, 74, 0.55);
  border: 1px solid rgba(90, 198, 224, 0.4);
  color: #bceeff;
}
.rag-chip b { color: #7df2ff; margin-right: 4px; }
.rag-chip i { font-style: normal; color: #8cd8c0; margin-left: 4px; font-family: monospace; }
.guard-pill {
  font-size: 9.5px;
  padding: 3px 7px;
  border-radius: 5px;
  background: rgba(34, 72, 46, 0.55);
  border: 1px solid rgba(130, 224, 146, 0.4);
  color: #c4f5c6;
}
.trace-loading { display: flex; align-items: center; gap: 8px; font-size: 11px; color: #96dcb8; padding: 6px 0; }
.spinner-dot { width: 7px; height: 7px; border-radius: 50%; background: #8ef5be; animation: fabPulse 1.1s infinite; }

.turn-answer {
  padding: 15px 16px;
  border-radius: 12px;
  background: linear-gradient(150deg, rgba(22, 48, 38, 0.9), rgba(13, 30, 24, 0.94));
  border: 1px solid #386852;
}
.answer-badge-row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; gap: 8px; }
.fallback-note { font-size: 10px; color: #e8c682; margin: 0 0 8px; }
.answer-markdown { font-size: 12px; line-height: 1.85; color: #e0f2e6; }
.answer-markdown :deep(strong) { color: #b8ffae; font-weight: 600; }
.answer-markdown :deep(.inline-kb) {
  display: inline-block;
  font-family: monospace;
  font-size: 9.5px;
  padding: 0 5px;
  margin: 0 2px;
  border-radius: 4px;
  background: rgba(74, 184, 214, 0.2);
  border: 1px solid rgba(108, 214, 242, 0.45);
  color: #96ecff;
}
.answer-markdown :deep(.md-li) { margin: 5px 0; padding-left: 4px; }
.answer-recs { margin: 12px 0 0; padding-left: 18px; font-size: 11px; line-height: 1.75; color: #b2d4be; }
.ui-action-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; padding-top: 12px; border-top: 1px solid #284b3c; }
.ui-action-btn {
  padding: 6px 11px;
  border-radius: 7px;
  border: 1px solid #498569;
  background: rgba(34, 74, 58, 0.65);
  color: #d6fce2;
  font-size: 10.5px;
}
.ui-action-btn:hover { background: #2c664e; border-color: #92f5be; }

.copilot-input-bar {
  display: flex;
  gap: 8px;
  padding: 14px 16px;
  border-top: 1px solid #223b31;
  background: rgba(9, 22, 18, 0.96);
}
.copilot-input-bar input {
  flex: 1;
  min-width: 0;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #335747;
  background: #0d1f19;
  color: #e4f4ea;
  font-size: 12px;
}
.copilot-input-bar input:focus { outline: none; border-color: #82ebb8; }
</style>

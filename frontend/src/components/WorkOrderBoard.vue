<template>
  <section class="panel work-order-board">
    <div class="panel-heading"><div><span class="eyebrow">ACTION & EVIDENCE</span><h2>运行处置 · 本地工单</h2></div><button class="button secondary" :disabled="busy" @click="load">刷新</button></div>
    <p class="body-copy">洞察 → 受理 → 处理 → 复核关闭。操作记录保存在本机，不下发设备指令；操作人是自报姓名。</p>
    <div v-if="error" role="alert" class="warning-note">{{ error }}</div>
    <form class="order-create" @submit.prevent="create">
      <label>运行洞察<select v-model="alertIndex" required><option value="" disabled>选择需要跟进的洞察</option><option v-for="item in actionable" :key="item.index" :value="item.index">{{ item.alert.title }}</option></select></label>
      <label>负责人<input v-model.trim="owner" maxlength="80" required placeholder="例如：能源管理员" /></label>
      <button class="button primary" :disabled="busy || alertIndex === ''">建立工单</button>
    </form>
    <div class="order-filters"><button v-for="(label, key) in filters" :key="key" :aria-pressed="filter === key" class="button secondary" @click="filter = key">{{ label }} · {{ count(key) }}</button></div>
    <p v-if="loading" role="status" class="body-copy">正在读取本地工单…</p>
    <div v-else-if="!visible.length" class="empty-state">当前分类暂无工单。可从上方运行洞察建立跟进记录。</div>
    <article v-for="order in visible" :key="order.id" class="order-card">
      <div class="panel-heading"><h3>{{ order.title }}</h3><span class="pill">{{ labels[order.status] }}</span></div>
      <p class="body-copy">{{ order.detail }}</p>
      <p class="small-muted">{{ order.source_day }} · 负责人 {{ order.owner }} · 数据指纹 {{ order.source_fingerprint }}</p>
      <details><summary>查看 {{ order.events.length }} 条证据记录</summary><ol><li v-for="(event, i) in order.events" :key="i"><b>{{ labels[event.status] }} · {{ event.actor }}</b><time>{{ new Date(event.at).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' }) }}</time><p>{{ event.note }}</p></li></ol></details>
      <form v-if="order.status !== 'closed'" class="order-transition" @submit.prevent="advance(order)">
        <label>操作人<input v-model.trim="draft(order.id).actor" required maxlength="80" placeholder="填写姓名" /></label>
        <label>处置 / 复核证据<textarea v-model.trim="draft(order.id).note" required maxlength="2000" placeholder="记录检查结果、处理措施或复核结论" rows="2" /></label>
        <button class="button secondary" :disabled="busy">{{ nextLabels[order.status] }}</button>
      </form>
    </article>
  </section>
</template>
<script setup>
import { computed, onMounted, reactive, ref, watch } from 'vue'
import axios from 'axios'
const props = defineProps({ day: String, alerts: { type: Array, default: () => [] } })
const api = axios.create({ baseURL: '/api/v1/operations', timeout: 15000 })
const orders = ref([]), owner = ref(''), alertIndex = ref(''), error = ref(''), busy = ref(false), loading = ref(false), filter = ref('open')
const drafts = reactive({})
const labels = { pending: '待受理', in_progress: '处理中', resolved: '待复核', closed: '已关闭' }
const filters = { open: '未关闭', pending: '待受理', in_progress: '处理中', resolved: '待复核', closed: '已关闭', all: '全部' }
const nextLabels = { pending: '受理工单 →', in_progress: '提交处理结果 →', resolved: '复核并关闭 →' }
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
watch(() => props.day, () => { alertIndex.value = '' })
onMounted(load)
</script>

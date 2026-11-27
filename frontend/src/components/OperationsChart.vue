<template><div ref="el" class="operations-chart" role="img" :aria-label="label" /></template>
<script setup>
import { ref, onMounted, onBeforeUnmount, watch } from 'vue'
import * as echarts from 'echarts/core'
import { LineChart, BarChart, PieChart, ScatterChart, SankeyChart, RadarChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent, MarkLineComponent, MarkPointComponent, RadarComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'

echarts.use([
  LineChart,
  BarChart,
  PieChart,
  ScatterChart,
  SankeyChart,
  RadarChart,
  GridComponent,
  TooltipComponent,
  LegendComponent,
  MarkLineComponent,
  MarkPointComponent,
  RadarComponent,
  CanvasRenderer,
])

const props = defineProps({ option: Object, label: { type: String, default: '园区分析图表' } })
const el = ref(null)
let chart, observer, motion
function render() {
  if (!chart || !props.option) return
  chart.setOption({ ...props.option, animation: !motion?.matches }, true)
}
onMounted(() => {
  motion = window.matchMedia('(prefers-reduced-motion: reduce)')
  motion.addEventListener('change', render)
  chart = echarts.init(el.value)
  render()
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(el.value)
})
watch(() => props.option, render, { deep: true })
onBeforeUnmount(() => {
  motion?.removeEventListener('change', render)
  observer?.disconnect()
  chart?.dispose()
})
</script>
<style scoped>.operations-chart { width: 100%; height: 290px; min-width: 0; }</style>

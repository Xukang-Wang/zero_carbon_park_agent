import { ref, watch, onBeforeUnmount } from 'vue'

/**
 * Smoothly tweens a reactive numeric getter using requestAnimationFrame.
 * Automatically respects prefers-reduced-motion.
 */
export function useAnimatedNumber(sourceGetter, duration = 420) {
  const initial = Number(sourceGetter()) || 0
  const displayed = ref(initial)
  let rafId = 0

  watch(sourceGetter, (nextVal) => {
    const target = Number(nextVal)
    if (!Number.isFinite(target)) return
    const reduced = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
    if (reduced) {
      displayed.value = target
      return
    }
    cancelAnimationFrame(rafId)
    const start = displayed.value
    const delta = target - start
    if (Math.abs(delta) < 1e-6) {
      displayed.value = target
      return
    }
    const t0 = performance.now()
    const step = (now) => {
      const p = Math.min(1, (now - t0) / duration)
      const eased = 1 - Math.pow(1 - p, 3)
      displayed.value = start + delta * eased
      if (p < 1) rafId = requestAnimationFrame(step)
      else displayed.value = target
    }
    rafId = requestAnimationFrame(step)
  })

  onBeforeUnmount(() => cancelAnimationFrame(rafId))
  return displayed
}

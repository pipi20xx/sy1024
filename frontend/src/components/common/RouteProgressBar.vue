<script setup lang="ts">
/**
 * RouteProgressBar — 全局顶部路由进度条（NProgress 风格）
 *
 * 目的：补齐「点击卡片 → 目标页 chunk 加载完成并挂载」这段没有任何反馈的空档，
 * 让任意一次路由跳转都能立刻看到顶部细进度条在走。
 *
 * 纯 CSS 实现，无第三方依赖；自动在 App 根挂载一次即可。
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

defineOptions({ name: 'RouteProgressBar' })

const router = useRouter()

const active = ref(false)
const percent = ref(0)

let trickleTimer: number | null = null
let hideTimer: number | null = null
let watchdogTimer: number | null = null

function clearTimers() {
  if (trickleTimer !== null) { window.clearInterval(trickleTimer); trickleTimer = null }
  if (hideTimer !== null) { window.clearTimeout(hideTimer); hideTimer = null }
  if (watchdogTimer !== null) { window.clearTimeout(watchdogTimer); watchdogTimer = null }
}

function start() {
  if (hideTimer !== null) { window.clearTimeout(hideTimer); hideTimer = null }
  active.value = true
  percent.value = Math.max(percent.value, 8)
  if (trickleTimer === null) {
    trickleTimer = window.setInterval(() => {
      // 越接近 90 增长越慢，模拟真实进度
      const remain = 90 - percent.value
      if (remain > 0) percent.value += Math.max(0.6, remain * 0.12)
    }, 180)
  }
  // 兜底：万一某个导航前后钩子没成对触发，10s 后自动收尾，避免进度条卡死
  if (watchdogTimer !== null) window.clearTimeout(watchdogTimer)
  watchdogTimer = window.setTimeout(done, 10000)
}

function done() {
  if (trickleTimer !== null) { window.clearInterval(trickleTimer); trickleTimer = null }
  if (watchdogTimer !== null) { window.clearTimeout(watchdogTimer); watchdogTimer = null }
  if (!active.value) return
  percent.value = 100
  if (hideTimer !== null) window.clearTimeout(hideTimer)
  hideTimer = window.setTimeout(() => {
    active.value = false
    percent.value = 0
    hideTimer = null
  }, 260)
}

let offBefore: (() => void) | null = null
let offAfter: (() => void) | null = null
let offError: (() => void) | null = null

onMounted(() => {
  offBefore = router.beforeEach(() => { start() })
  offAfter = router.afterEach(() => { done() })
  offError = router.onError(() => { done() })
})

onBeforeUnmount(() => {
  offBefore?.()
  offAfter?.()
  offError?.()
  clearTimers()
})
</script>

<template>
  <div class="route-progress" :class="{ 'route-progress--active': active }" aria-hidden="true">
    <div class="route-progress__bar" :style="{ width: percent + '%' }" />
  </div>
</template>

<style scoped>
.route-progress {
  position: fixed;
  z-index: 2147483005;
  inset-block-start: 0;
  inset-inline-start: 0;
  block-size: 2px;
  inline-size: 100%;
  opacity: 0;
  pointer-events: none;
  transition: opacity 0.25s ease;
}

.route-progress--active {
  opacity: 1;
}

.route-progress__bar {
  block-size: 100%;
  inline-size: 0;
  background-color: rgb(var(--v-theme-primary));
  box-shadow: 0 0 8px rgba(var(--v-theme-primary), 0.65);
  transition: width 0.2s ease;
}

@media (prefers-reduced-motion: reduce) {
  .route-progress__bar {
    transition: none;
  }
}
</style>

<script setup lang="ts">
/**
 * TaskProgressPill — 全局长任务悬浮进度胶囊
 *
 * 扫描 / 下载 / 识别 等后台任务进行中时，右下角浮出一个小胶囊，
 * 不打断当前页面也能看到进度，切页面也一直在（挂在 DefaultLayout）。
 * 数据来源：useSystemStore 的 scanProgress / downloadProgress。
 */
import { computed } from 'vue'
import { useSystemStore } from '@/stores'

defineOptions({ name: 'TaskProgressPill' })

const store = useSystemStore()

function isRunning(p: { status: string } | null | undefined) {
  return !!p && (p.status === 'running' || p.status === 'scanning')
}

const current = computed(() => {
  const s = store.scanProgress
  const d = store.downloadProgress
  return isRunning(s) ? s : isRunning(d) ? d : null
})

const active = computed(() => current.value !== null)

const label = computed(() => {
  const c = current.value
  if (!c) return ''
  if (c.message) return c.message
  return c.status === 'scanning' ? '扫描中…' : '处理中…'
})

const percent = computed<number | null>(() => {
  const c = current.value
  if (!c || !c.total || c.total <= 0) return null
  return Math.min(100, Math.round((c.current / c.total) * 100))
})
</script>

<template>
  <transition name="task-pill">
    <div v-if="active" class="task-pill" role="status" aria-live="polite">
      <v-progress-circular
        v-if="percent === null"
        indeterminate
        size="16"
        width="2"
        color="primary"
      />
      <v-progress-circular
        v-else
        :model-value="percent ?? 0"
        size="16"
        width="2"
        color="primary"
      />
      <span class="task-pill__text">{{ label }}</span>
      <span v-if="percent !== null" class="task-pill__pct">{{ percent }}%</span>
    </div>
  </transition>
</template>

<style scoped>
.task-pill {
  position: fixed;
  z-index: 2147482999;
  inset-block-end: 20px;
  inset-inline-end: 20px;
  display: flex;
  align-items: center;
  gap: 8px;
  max-inline-size: 340px;
  padding: 8px 14px;
  border: 1px solid rgba(var(--v-theme-on-surface), 0.08);
  border-radius: 999px;
  background: rgba(var(--v-theme-surface), 0.92);
  backdrop-filter: blur(10px);
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.18);
  color: rgb(var(--v-theme-on-surface));
  font-size: 13px;
}

.task-pill__text {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.task-pill__pct {
  font-variant-numeric: tabular-nums;
  opacity: 0.7;
}

.task-pill-enter-active,
.task-pill-leave-active {
  transition: opacity 0.2s ease, transform 0.2s ease;
}

.task-pill-enter-from,
.task-pill-leave-to {
  opacity: 0;
  transform: translateY(8px);
}

@media (max-width: 600px) {
  .task-pill {
    inset-inline-end: 12px;
    inset-block-end: 12px;
    max-inline-size: 72vw;
  }
}
</style>

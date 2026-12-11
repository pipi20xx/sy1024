<script setup lang="ts">
/**
 * LoadingBanner — 加载态「波浪点」动画
 *
 * 用于详情页 / 列表首屏异步拉取数据时，用它替代整块静态骨架屏，
 * 给出明确的「正在加载」动画反馈（相比骨架屏更轻、更有动感）。
 *
 * Props:
 *  - text: 可选说明文案（如「正在加载详情…」）
 */
defineOptions({ name: 'LoadingBanner' })

withDefaults(defineProps<{ text?: string }>(), { text: '' })
</script>

<template>
  <div class="loading-banner" role="status" aria-live="polite" aria-busy="true">
    <div class="loading-banner__content" :class="{ 'loading-banner__content--with-text': Boolean(text) }">
      <div class="wave-loader">
        <span class="wave-dot" />
        <span class="wave-dot" />
        <span class="wave-dot" />
        <span class="wave-dot" />
      </div>
      <div v-if="text" class="loading-banner__text">{{ text }}</div>
    </div>
  </div>
</template>

<style scoped>
.loading-banner {
  display: flex;
  align-items: center;
  justify-content: center;
  inline-size: 100%;
  min-block-size: 24vh;
}

.loading-banner__content {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 18px;
  padding: 1rem 1.75rem;
}

.wave-loader {
  display: flex;
  align-items: center;
  block-size: 40px;
  gap: 6px;
}

.wave-dot {
  inline-size: 8px;
  block-size: 8px;
  border-radius: 50%;
  background-color: rgb(var(--v-theme-primary));
  animation: am-wave 1.5s ease-in-out infinite;
}

.wave-dot:nth-child(1) {
  animation-delay: 0s;
}
.wave-dot:nth-child(2) {
  animation-delay: 0.2s;
}
.wave-dot:nth-child(3) {
  animation-delay: 0.4s;
}
.wave-dot:nth-child(4) {
  animation-delay: 0.6s;
}

.loading-banner__text {
  color: rgba(var(--v-theme-on-surface), 0.6);
  font-size: 0.9rem;
  font-weight: 500;
  letter-spacing: 0.08em;
}

@keyframes am-wave {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-15px);
  }
}

@media (prefers-reduced-motion: reduce) {
  .wave-dot {
    animation: none;
    opacity: 0.65;
  }
}
</style>

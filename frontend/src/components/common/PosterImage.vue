<script setup lang="ts">
/**
 * PosterImage — 统一封面图组件
 *
 * 收敛全站海报/剧照的加载体验：
 *  - 统一骨架占位（#placeholder）
 *  - 加载失败兜底图标（#error），不再出现浏览器裂图
 *  - 默认懒加载（eager 可关），减少首屏图片请求
 *  - 挂载时轻微淡入（尊重 reduced-motion）
 *
 * 用法：
 *   <PosterImage :src="url" aspect-ratio="2/3" rounded="xl" class="elevation-4" />
 * 无 src 或加载失败时渲染等比例兜底块。
 */
import { ref } from 'vue'

defineOptions({ name: 'PosterImage' })

withDefaults(
  defineProps<{
    src?: string | null
    aspectRatio?: string | number
    rounded?: string | boolean
    cover?: boolean
    alt?: string
    eager?: boolean
    fallbackIcon?: string
  }>(),
  {
    src: '',
    aspectRatio: '',
    rounded: 'lg',
    cover: true,
    alt: '',
    eager: false,
    fallbackIcon: 'mdi-image-off-outline',
  },
)

const failed = ref(false)
</script>

<template>
  <v-img
    v-if="src && !failed"
    :src="src"
    :aspect-ratio="aspectRatio || undefined"
    :rounded="rounded"
    :cover="cover"
    :alt="alt"
    :eager="eager"
    class="poster-image"
    @error="failed = true"
  >
    <template #placeholder>
      <v-skeleton-loader type="image" />
    </template>
    <template #error>
      <div class="poster-image__fallback">
        <v-icon :icon="fallbackIcon" size="28" />
      </div>
    </template>
  </v-img>

  <div
    v-else
    class="poster-image__fallback poster-image__fallback--static"
    :style="aspectRatio ? { aspectRatio: String(aspectRatio) } : undefined"
  >
    <v-icon :icon="fallbackIcon" size="28" />
  </div>
</template>

<style scoped>
.poster-image {
  animation: poster-image-in 0.28s ease both;
}

.poster-image__fallback {
  display: flex;
  align-items: center;
  justify-content: center;
  inline-size: 100%;
  block-size: 100%;
  min-block-size: 100%;
  background: rgba(var(--v-theme-on-surface), 0.06);
  color: rgba(var(--v-theme-on-surface), 0.32);
  border-radius: inherit;
}

.poster-image__fallback--static {
  inline-size: 100%;
  block-size: 100%;
  min-block-size: 100%;
}

@keyframes poster-image-in {
  from {
    opacity: 0.85;
  }
  to {
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .poster-image {
    animation: none;
  }
}
</style>

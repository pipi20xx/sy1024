<script setup lang="ts">
/**
 * EmptyState — 统一空状态 / 错误占位
 *
 * 供 AsyncState 的 empty / error 插槽默认使用，也可单独使用。
 * 图标、标题、描述均可选。
 */
defineOptions({ name: 'EmptyState' })

withDefaults(
  defineProps<{
    icon?: string
    iconColor?: string
    title?: string
    description?: string
  }>(),
  {
    icon: 'mdi-inbox-outline',
    iconColor: '',
    title: '暂无数据',
    description: '',
  },
)
</script>

<template>
  <div class="am-empty-state">
    <v-icon :icon="icon" size="56" :color="iconColor || undefined" class="am-empty-state__icon" />
    <div v-if="title" class="text-subtitle-1 font-weight-medium">{{ title }}</div>
    <div v-if="description" class="text-body-2 text-medium-emphasis mt-1">{{ description }}</div>
    <slot />
  </div>
</template>

<style scoped>
.am-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 32px 16px;
  inline-size: 100%;
}

.am-empty-state__icon {
  margin-block-end: 8px;
  opacity: 0.7;
}
</style>

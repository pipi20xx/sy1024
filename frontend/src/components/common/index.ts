/**
 * components/common — 公共组件 barrel
 *
 * 统一导出本目录下可复用的通用组件，便于 `import { X } from '@/components/common'`。
 * 说明：历史代码多为按路径直接引用（如 '@/components/common/ConfirmDialog.vue'），
 * 此 barrel 仅做增量收口，不改变原有直接引用方式。
 */
export { default as LoadingBanner } from './LoadingBanner.vue'
export { default as EmptyState } from './EmptyState.vue'
export { default as AsyncState } from './AsyncState.vue'
export { default as RouteProgressBar } from './RouteProgressBar.vue'
export { default as PosterImage } from './PosterImage.vue'
export { default as TaskProgressPill } from './TaskProgressPill.vue'
export { default as ConfirmDialog } from './ConfirmDialog.vue'
export { default as LogTerminal } from './LogTerminal.vue'
export { default as PasswordInput } from './PasswordInput.vue'

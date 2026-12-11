/**
 * useUnsavedGuard — 「有未保存修改」离开提醒
 *
 * 当表单脏标志为 true 时，关闭/刷新浏览器标签页会触发浏览器原生确认框，
 * 避免误关导致丢失未保存的配置。
 *
 * 说明：页面内的「路由切换 / 切换 Tab」能否拦截取决于承载方式——
 * 组件级 Tab 切换无法取消卸载，需要各页自行在切换前调用确认；
 * 本 composable 先覆盖最常见也最危险的「关标签 / 刷新」场景。
 *
 * 用法：
 *   const isDirty = computed(() => JSON.stringify(form) !== snapshot.value)
 *   useUnsavedGuard(isDirty)
 */
import { onBeforeUnmount, onMounted, type Ref } from 'vue'

export function useUnsavedGuard(isDirty: Ref<boolean>, message = '有未保存的修改，确定离开吗？') {
  function beforeUnload(event: BeforeUnloadEvent) {
    if (!isDirty.value) return
    event.preventDefault()
    event.returnValue = message
    return message
  }

  onMounted(() => window.addEventListener('beforeunload', beforeUnload))
  onBeforeUnmount(() => window.removeEventListener('beforeunload', beforeUnload))

  return { beforeUnload }
}

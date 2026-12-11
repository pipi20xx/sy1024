/**
 * useAsyncList — 列表异步数据层统一封装
 *
 * 收口各列表页重复的 loading / 分页 / 竞态 / 重试 逻辑：
 *  - 内部维护请求序号，只有最后一次响应写回（天然防竞态/过期响应）
 *  - refresh() 重置并重新加载；loadMore() 追加下一页
 *  - 可接入防抖（筛选用）
 *
 * 目标：后续把列表页的 fetch 逻辑逐步迁移到本 composable，减少各写一套带来的不一致与 bug。
 *
 * 用法：
 *   const { items, loading, error, hasMore, total, refresh, loadMore } = useAsyncList({
 *     pageSize: 20,
 *     fetch: async ({ page, pageSize }) => {
 *       const data = await someApi.list({ offset: page * pageSize, limit: pageSize })
 *       return { items: data.items, total: data.total, hasMore: data.items.length >= pageSize }
 *     },
 *   })
 */
import { ref, type Ref } from 'vue'

export interface AsyncListPage<T> {
  items: T[]
  total?: number
  hasMore?: boolean
}

export interface UseAsyncListOptions<T> {
  /** 拉取一页数据；page 从 0 开始 */
  fetch: (params: { page: number; pageSize: number }) => Promise<AsyncListPage<T>>
  pageSize?: number
  /** 创建时是否立即加载，默认 true */
  immediate?: boolean
  /** 用于去重的唯一键，默认 item.id */
  keyOf?: (item: T) => string | number
}

export function useAsyncList<T = any>(options: UseAsyncListOptions<T>) {
  const pageSize = options.pageSize ?? 20
  const keyOf: (item: T) => string | number = options.keyOf ?? ((item: any) => item?.id)

  const items = ref<T[]>([]) as Ref<T[]>
  const loading = ref(false)
  const error = ref<string | null>(null)
  const page = ref(0)
  const hasMore = ref(true)
  const total = ref(0)

  let seq = 0

  async function load(reset: boolean) {
    if (!reset && (!hasMore.value || loading.value)) return
    const mySeq = ++seq
    loading.value = true
    if (reset) error.value = null
    try {
      const res = await options.fetch({ page: reset ? 0 : page.value, pageSize })
      if (mySeq !== seq) return // 过期响应丢弃
      const batch = res.items ?? []
      if (reset) {
        items.value = batch
        page.value = 0
      } else {
        const seen = new Set(items.value.map((i) => keyOf(i)))
        for (const item of batch) {
          if (!seen.has(keyOf(item))) items.value.push(item)
        }
      }
      total.value = res.total ?? items.value.length
      hasMore.value = res.hasMore ?? batch.length >= pageSize
      page.value += 1
    } catch (e: any) {
      if (mySeq === seq) error.value = e?.message || '加载失败'
    } finally {
      if (mySeq === seq) loading.value = false
    }
  }

  function refresh() {
    return load(true)
  }
  function loadMore() {
    return load(false)
  }

  if (options.immediate !== false) {
    void load(true)
  }

  return { items, loading, error, page, hasMore, total, refresh, loadMore }
}

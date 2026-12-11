/**
 * check-icons.mjs — 校验源码里用到的 mdi 图标名是否都存在于 @mdi/font
 *
 * 背景：@mdi/font 是固定版本，代码里若写了字体中不存在的图标名（如 mdi-stop-outline），
 * DOM 会渲染出 <i class="mdi-xxx">，但字形为空 → 界面上就是"空白图标"，很难肉眼发现。
 * 本脚本扫描 src 下所有 .vue/.ts 用到的 mdi-* 名称，与 @mdi/font 的 CSS 定义比对，列出缺失项。
 *
 * 用法：node scripts/check-icons.mjs   （或 npm run check:icons）
 * 退出码：存在缺失图标时返回 1，可用于 CI / pre-commit。
 */
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const srcDir = path.join(root, 'src')
const fontCss = path.join(root, 'node_modules/@mdi/font/css/materialdesignicons.min.css')

function walk(dir, out = []) {
  for (const name of fs.readdirSync(dir)) {
    if (name === 'node_modules') continue
    const p = path.join(dir, name)
    const st = fs.statSync(p)
    if (st.isDirectory()) walk(p, out)
    else if (/\.(vue|ts)$/.test(name)) out.push(p)
  }
  return out
}

if (!fs.existsSync(fontCss)) {
  console.error(`[check-icons] 找不到 @mdi/font CSS：${fontCss}`)
  process.exit(2)
}

const used = new Map()
const re = /\bmdi-[a-z0-9]+(?:-[a-z0-9]+)*\b/g
for (const f of walk(srcDir)) {
  const s = fs.readFileSync(f, 'utf8')
  let m
  while ((m = re.exec(s))) {
    const t = m[0]
    if (!used.has(t)) used.set(t, new Set())
    used.get(t).add(path.relative(srcDir, f))
  }
}

const css = fs.readFileSync(fontCss, 'utf8')
const defined = new Set()
for (const m of css.matchAll(/\.(mdi-[a-z0-9-]+)(?=[:{,\s])/g)) defined.add(m[1])

const missing = []
for (const [t, files] of used) {
  if (!defined.has(t)) missing.push([t, [...files]])
}
missing.sort((a, b) => a[0].localeCompare(b[0]))

if (missing.length === 0) {
  console.log(`[check-icons] OK：共 ${used.size} 个图标名，全部存在于 @mdi/font。`)
  process.exit(0)
}

console.error(`[check-icons] 发现 ${missing.length} 个 @mdi/font 中不存在的图标名（会显示为空白）：`)
for (const [t, files] of missing) {
  console.error(`  - ${t}\n      ${files.join('\n      ')}`)
}
process.exit(1)

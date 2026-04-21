# 前端代码结构

Nuxt 4 应用，全部位于 `frontend/app/`。页面路由由 `pages/` 目录自动生成。

## 目录结构

```
frontend/
├── nuxt.config.ts                   # Nuxt 配置（Pinia、代理、runtimeConfig）
├── package.json
└── app/
    ├── app.vue                      # 全局入口 + 深色主题样式
    ├── layouts/
    │   └── default.vue              # 顶部导航布局
    ├── composables/
    │   ├── useApi.ts                # fetch 封装 + runtime baseURL
    │   └── useWs.ts                 # WebSocket 订阅决策流
    └── pages/
        ├── index.vue                # 仪表盘：health / 配置摘要 / WS 最新消息
        ├── strategies/index.vue     # 策略列表 + 手动运行 + 重载调度
        ├── decisions.vue            # 决策日志表
        ├── orders.vue               # 订单记录表
        ├── settings.vue             # 交易所 / AI 凭据表单
        └── backtest.vue             # 简易回测
```

## 路由表

| 路径 | 文件 | 功能 |
|------|------|------|
| `/` | `pages/index.vue` | 仪表盘 |
| `/strategies` | `pages/strategies/index.vue` | 策略管理 |
| `/decisions` | `pages/decisions.vue` | 决策日志 |
| `/orders` | `pages/orders.vue` | 订单记录 |
| `/settings` | `pages/settings.vue` | 凭据与参数 |
| `/backtest` | `pages/backtest.vue` | 回测工具 |

## 后端通信

### `useApi` - REST

[`app/composables/useApi.ts`](../frontend/app/composables/useApi.ts)：

```ts
const { fetchJson } = useApi()
const list = await fetchJson<Strategy[]>('/api/strategies')
await fetchJson('/api/strategies/1/run?dry_run=true', { method: 'POST' })
```

`baseURL` 来自 `runtimeConfig.public.apiBase`，通过环境变量 `NUXT_PUBLIC_API_BASE` 覆盖，默认 `http://127.0.0.1:8000`。

### `useDecisionStream` - WebSocket

[`app/composables/useWs.ts`](../frontend/app/composables/useWs.ts)：

```vue
<script setup>
const { lastMessage } = useDecisionStream()
</script>
<template>
  <pre>{{ lastMessage }}</pre>
</template>
```

自动连接 `ws://127.0.0.1:8000/ws`，每次收到广播更新 `lastMessage`。

### Dev 代理

[`nuxt.config.ts`](../frontend/nuxt.config.ts) 预置了 dev 代理，dev 时 `/api` 和 `/ws` 都会转发给后端，**但现有组件直接使用 `apiBase` 走跨域 + CORS**，代理主要用于生产环境（后端托管静态前端时同源）。

## 样式

全局样式在 [`app.vue`](../frontend/app/app.vue) 的 `<style>` 内，提供了统一的深色主题类：

| 类名 | 用途 |
|------|------|
| `.card` | 卡片容器 |
| `.btn` | 蓝色圆角按钮 |
| `.muted` | 灰色说明文字 |
| `.ok` / `.err` | 成功 / 失败强调 |

表格、input、select 有全局样式覆盖，无需每页重复编写。

## 新增页面

1. 在 `app/pages/` 新建 `.vue` 文件（支持子目录嵌套）
2. 在 `app/layouts/default.vue` 顶部导航添加 `<NuxtLink>`
3. （可选）新建 Pinia store 于 `app/stores/`（已安装 `@pinia/nuxt`）

示例：

```vue
<!-- app/pages/positions.vue -->
<script setup lang="ts">
const { fetchJson } = useApi()
const rows = ref([])
onMounted(async () => {
  rows.value = await fetchJson('/api/positions')
})
</script>
<template>
  <div>
    <h1>持仓</h1>
    <div class="card">
      <table>…</table>
    </div>
  </div>
</template>
```

## 生产构建

```bash
cd frontend
pnpm build
```

产物在 `frontend/.output/public/`。后端 `main.py` 若检测到该目录会自动挂载到 `/`，此时前端与 API 同源，浏览器直接访问 `http://<服务>:8000/` 即可。

<script setup lang="ts">
const { fetchJson } = useApi()
const { lastMessage } = useDecisionStream()

const health = ref<{ status?: string }>({})
const summary = ref<Record<string, unknown>>({})

onMounted(async () => {
  try {
    health.value = await fetchJson('/api/health')
    summary.value = await fetchJson('/api/settings/summary')
  } catch (e: unknown) {
    health.value = { status: `error: ${e instanceof Error ? e.message : String(e)}` }
  }
})
</script>

<template>
  <div>
    <h1>仪表盘</h1>
    <p class="muted">后端健康检查与配置摘要；WebSocket 实时推送最近一次决策事件。</p>
    <div class="card">
      <div><strong>/api/health</strong>: {{ health }}</div>
    </div>
    <div class="card">
      <div><strong>配置摘要</strong></div>
      <pre style="white-space: pre-wrap; font-size: 0.85rem">{{ JSON.stringify(summary, null, 2) }}</pre>
    </div>
    <div class="card">
      <div><strong>WS 最新消息</strong></div>
      <pre style="white-space: pre-wrap; font-size: 0.8rem">{{ lastMessage || '（等待推送…）' }}</pre>
    </div>
  </div>
</template>

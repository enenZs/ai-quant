<script setup lang="ts">
const { fetchJson } = useApi()

type Row = {
  id: number
  strategy_id: number | null
  parsed_action: string | null
  confidence: number | null
  risk_passed: boolean
  executed: boolean
  execution_message: string | null
}

const rows = ref<Row[]>([])
const err = ref('')

onMounted(async () => {
  try {
    rows.value = await fetchJson<Row[]>('/api/decisions?limit=80')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
})
</script>

<template>
  <div>
    <h1>决策日志</h1>
    <p v-if="err" class="err">{{ err }}</p>
    <div class="card">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>策略</th>
            <th>动作</th>
            <th>置信度</th>
            <th>风控</th>
            <th>已执行</th>
            <th>说明</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.id">
            <td>{{ r.id }}</td>
            <td>{{ r.strategy_id }}</td>
            <td>{{ r.parsed_action }}</td>
            <td>{{ r.confidence?.toFixed?.(2) }}</td>
            <td :class="r.risk_passed ? 'ok' : 'err'">{{ r.risk_passed ? '通过' : '拒绝' }}</td>
            <td>{{ r.executed ? '是' : '否' }}</td>
            <td class="muted">{{ r.execution_message }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

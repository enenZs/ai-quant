<script setup lang="ts">
const { fetchJson } = useApi()

const rows = ref<Record<string, unknown>[]>([])
const err = ref('')

onMounted(async () => {
  try {
    rows.value = await fetchJson<Record<string, unknown>[]>('/api/orders?limit=80')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
})
</script>

<template>
  <div>
    <h1>订单</h1>
    <p v-if="err" class="err">{{ err }}</p>
    <div class="card">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>模式</th>
            <th>标的</th>
            <th>方向</th>
            <th>状态</th>
            <th>时间</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="String(r.id)">
            <td>{{ r.id }}</td>
            <td>{{ r.mode }}</td>
            <td>{{ r.symbol }}</td>
            <td>{{ r.side }}</td>
            <td>{{ r.status }}</td>
            <td class="muted">{{ r.created_at }}</td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup lang="ts">
const { fetchJson } = useApi()

type Strategy = {
  id: number
  name: string
  symbol: string
  timeframe: string
  trigger_type: string
  enabled: boolean
}

const list = ref<Strategy[]>([])
const err = ref('')
const loading = ref(false)
const dryRun = ref(true)

async function load() {
  loading.value = true
  err.value = ''
  try {
    list.value = await fetchJson<Strategy[]>('/api/strategies')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  } finally {
    loading.value = false
  }
}

async function run(id: number) {
  err.value = ''
  try {
    const r = await fetchJson(`/api/strategies/${id}/run?dry_run=${dryRun.value}`, { method: 'POST' })
    alert(JSON.stringify(r, null, 2))
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
}

async function reloadEngine() {
  try {
    await fetchJson('/api/strategies/engine/reload', { method: 'POST' })
    alert('调度已重载')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
}

onMounted(load)
</script>

<template>
  <div>
    <h1>策略</h1>
    <p class="muted">手动触发将调用 AI 并（在非 dry-run 且通过风控时）下单。</p>
    <div class="card" style="display: flex; gap: 1rem; align-items: center; flex-wrap: wrap">
      <label style="display: flex; align-items: center; gap: 0.35rem; margin: 0">
        <input v-model="dryRun" type="checkbox" style="width: auto" />
        Dry-run（仅决策）
      </label>
      <button class="btn" type="button" :disabled="loading" @click="load">刷新</button>
      <button class="btn" type="button" @click="reloadEngine">重载调度</button>
    </div>
    <p v-if="err" class="err">{{ err }}</p>
    <div class="card">
      <table>
        <thead>
          <tr>
            <th>ID</th>
            <th>名称</th>
            <th>标的</th>
            <th>周期</th>
            <th>触发</th>
            <th>启用</th>
            <th />
          </tr>
        </thead>
        <tbody>
          <tr v-for="s in list" :key="s.id">
            <td>{{ s.id }}</td>
            <td>{{ s.name }}</td>
            <td>{{ s.symbol }}</td>
            <td>{{ s.timeframe }}</td>
            <td>{{ s.trigger_type }}</td>
            <td>{{ s.enabled ? '是' : '否' }}</td>
            <td><button class="btn" type="button" @click="run(s.id)">运行一次</button></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

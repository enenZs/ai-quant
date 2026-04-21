<script setup lang="ts">
const { fetchJson } = useApi()

const body = reactive({
  name: 'demo',
  symbol: 'BTC/USDT:USDT',
  timeframe: '1d',
  limit: 180,
})
const result = ref<unknown>(null)
const err = ref('')

async function run() {
  err.value = ''
  try {
    result.value = await fetchJson('/api/backtest/simple', {
      method: 'POST',
      body: JSON.stringify(body),
    })
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
}
</script>

<template>
  <div>
    <h1>简易回测</h1>
    <p class="muted">买入持有基准收益（Phase 5 占位）。</p>
    <div class="card">
      <label>名称</label>
      <input v-model="body.name" />
      <label>交易对</label>
      <input v-model="body.symbol" />
      <label>周期</label>
      <input v-model="body.timeframe" />
      <label>K 线数量</label>
      <input v-model.number="body.limit" type="number" />
      <p style="margin-top: 1rem">
        <button class="btn" type="button" @click="run">运行</button>
      </p>
    </div>
    <p v-if="err" class="err">{{ err }}</p>
    <div v-if="result" class="card">
      <pre style="white-space: pre-wrap; font-size: 0.85rem">{{ JSON.stringify(result, null, 2) }}</pre>
    </div>
  </div>
</template>

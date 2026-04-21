<script setup lang="ts">
const { fetchJson, base } = useApi()

const summary = ref<Record<string, unknown>>({})
const err = ref('')
const ok = ref('')

const ex = reactive({
  name: '主账户',
  exchange_id: 'binance',
  api_key: '',
  secret: '',
  password: '',
  sandbox: false,
  default_type: 'swap',
})

const ai = reactive({
  name: 'OpenAI',
  provider: 'openai',
  api_key: '',
  model: 'gpt-4o-mini',
})

onMounted(async () => {
  try {
    summary.value = await fetchJson('/api/settings/summary')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
})

async function saveExchange() {
  err.value = ''
  ok.value = ''
  try {
    await fetchJson('/api/settings/exchange', {
      method: 'POST',
      body: JSON.stringify(ex),
    })
    ok.value = '交易所凭据已保存（加密）'
    summary.value = await fetchJson('/api/settings/summary')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
}

async function saveAi() {
  err.value = ''
  ok.value = ''
  try {
    await fetchJson('/api/settings/ai', {
      method: 'POST',
      body: JSON.stringify(ai),
    })
    ok.value = 'AI 凭据已保存'
    summary.value = await fetchJson('/api/settings/summary')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : String(e)
  }
}
</script>

<template>
  <div>
    <h1>设置</h1>
    <p class="muted">API 地址：<code>{{ base }}</code></p>
    <p v-if="err" class="err">{{ err }}</p>
    <p v-if="ok" class="ok">{{ ok }}</p>
    <div class="card">
      <strong>当前环境</strong>
      <pre style="white-space: pre-wrap; font-size: 0.85rem">{{ JSON.stringify(summary, null, 2) }}</pre>
    </div>
    <div class="card">
      <h3>交易所（CCXT）</h3>
      <label>显示名称</label>
      <input v-model="ex.name" />
      <label>exchange_id（如 binance）</label>
      <input v-model="ex.exchange_id" />
      <label>API Key</label>
      <input v-model="ex.api_key" autocomplete="off" />
      <label>Secret</label>
      <input v-model="ex.secret" type="password" autocomplete="off" />
      <label>Passphrase（部分所必需）</label>
      <input v-model="ex.password" autocomplete="off" />
      <label>default_type</label>
      <input v-model="ex.default_type" />
      <label style="display: flex; align-items: center; gap: 0.35rem; margin-top: 0.75rem">
        <input v-model="ex.sandbox" type="checkbox" style="width: auto" />
        测试网
      </label>
      <p style="margin-top: 1rem">
        <button class="btn" type="button" @click="saveExchange">保存交易所</button>
      </p>
    </div>
    <div class="card">
      <h3>AI Provider</h3>
      <label>名称</label>
      <input v-model="ai.name" />
      <label>provider（openai / anthropic / openrouter）</label>
      <input v-model="ai.provider" />
      <label>API Key</label>
      <input v-model="ai.api_key" type="password" autocomplete="off" />
      <label>模型</label>
      <input v-model="ai.model" />
      <p style="margin-top: 1rem">
        <button class="btn" type="button" @click="saveAi">保存 AI</button>
      </p>
      <p class="muted">环境变量仍可在后端 <code>.env</code> 中配置 OPENAI_API_KEY 等。</p>
    </div>
  </div>
</template>

import { onUnmounted, ref, watch } from 'vue'

export function useDecisionStream() {
  const config = useRuntimeConfig()
  const lastMessage = ref<string | null>(null)
  let ws: WebSocket | null = null

  const connect = () => {
    const u = (config.public.wsBase as string).replace(/^http/, 'ws')
    ws = new WebSocket(`${u}/ws`)
    ws.onmessage = (ev) => {
      lastMessage.value = ev.data as string
    }
    ws.onerror = () => {
      lastMessage.value = JSON.stringify({ type: 'error', message: 'ws error' })
    }
  }

  connect()

  onUnmounted(() => {
    ws?.close()
  })

  return { lastMessage }
}

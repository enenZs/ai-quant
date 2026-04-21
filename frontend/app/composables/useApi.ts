export function useApi() {
  const config = useRuntimeConfig()
  const base = config.public.apiBase as string

  async function fetchJson<T>(path: string, options: RequestInit = {}): Promise<T> {
    const url = path.startsWith('http') ? path : `${base.replace(/\/$/, '')}${path}`
    const res = await fetch(url, {
      ...options,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    })
    if (!res.ok) {
      const t = await res.text()
      throw new Error(t || res.statusText)
    }
    return res.json() as Promise<T>
  }

  return { base, fetchJson }
}

// Every request goes through here. The Vite dev server proxies /api to FastAPI.

export async function api(path, { method = 'GET', body, admin = false } = {}) {
  const headers = {}
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (admin) headers['X-Admin-Token'] = sessionStorage.getItem('adminToken') || ''

  const res = await fetch('/api' + path, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
  })
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    const detail = data && data.detail
    const message = typeof detail === 'string'
      ? detail
      : Array.isArray(detail)
        ? detail.map((d) => d.msg).join('; ')
        : 'Request failed'
    const error = new Error(message)
    error.status = res.status
    throw error
  }
  return data
}

export const money = (n) => `$${Number(n).toFixed(2)}`

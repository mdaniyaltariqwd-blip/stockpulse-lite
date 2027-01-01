const API = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')

function url(path, params) {
  const target = `${API}${path}`
  if (!params) return target
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  })
  const qs = search.toString()
  return qs ? `${target}?${qs}` : target
}

export async function getJson(path, params) {
  const response = await fetch(url(path, params))
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(detail || `Request failed: ${response.status}`)
  }
  return response.json()
}

export async function postJson(path, body) {
  const response = await fetch(url(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  if (!response.ok) {
    const detail = await response.text()
    throw new Error(detail || `Request failed: ${response.status}`)
  }
  return response.json()
}

export function exportUrl(params) {
  return url('/api/export/summary.csv', params)
}

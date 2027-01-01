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

async function readError(response) {
  const text = await response.text()
  try {
    const payload = JSON.parse(text)
    if (typeof payload.detail === 'string') return payload.detail
  } catch {
    // The API sometimes returns a plain-text error body.
  }
  return text || `Request failed: ${response.status}`
}

async function request(path, options) {
  let response
  try {
    response = await fetch(path, options)
  } catch {
    throw new Error('The analytics API did not respond. Check that the backend is running.')
  }
  if (!response.ok) {
    if (response.status >= 500) throw new Error('The analytics API did not respond. Check that the backend is running.')
    throw new Error(await readError(response))
  }
  return response.json()
}

export async function getJson(path, params) {
  return request(url(path, params))
}

export async function postJson(path, body) {
  return request(url(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
}

export function exportUrl(params) {
  return url('/api/export/summary.csv', params)
}

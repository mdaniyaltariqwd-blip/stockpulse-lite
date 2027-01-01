const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function money(value) {
  return `£${Number(value || 0).toLocaleString('en-GB', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`
}

export function compactMoney(value) {
  const amount = Number(value || 0)
  const abs = Math.abs(amount)
  if (abs >= 1_000_000) return `£${(amount / 1_000_000).toFixed(abs >= 10_000_000 ? 1 : 1)}m`
  if (abs >= 1000) return `£${Math.round(amount / 1000)}k`
  return `£${Math.round(amount)}`
}

export function monthLabel(value) {
  const text = String(value || '')
  if (!/^\d{4}-\d{2}$/.test(text)) return text
  const [year, month] = text.split('-')
  return `${MONTHS[Number(month) - 1]} ${year.slice(2)}`
}

export function plainText(value) {
  return String(value || '')
    .replace(/[`*_]+/g, '')
    .replace(/^#{1,6}\s*/gm, '')
    .replace(/^\s*[-*]\s+/gm, '')
    .replace(/\s+/g, ' ')
    .trim()
}

export function answerBlocks(value) {
  return String(value || '')
    .split(/\n{2,}/)
    .map((block) => block.split('\n').map((line) => plainText(line)).filter(Boolean))
    .filter((lines) => lines.length)
}

export function shortLabel(value, limit = 16) {
  const text = String(value || '')
  return text.length > limit ? `${text.slice(0, limit - 1)}…` : text
}

export function sourceLabel(source) {
  const labels = {
    'analytics API': 'Analytics API',
    'GET /api/summary': 'Summary endpoint',
    'GET /api/products/top': 'Top products endpoint',
    'GET /api/products/watchlist': 'Watchlist endpoint',
    'GET /api/countries': 'Countries endpoint',
    'GET /api/customers': 'Customers endpoint',
    'GET /api/predict': 'Prediction endpoint',
    'data_dictionary.md': 'Data dictionary',
    'retail_kpi_guide.md': 'Retail KPI guide',
    'pricing_documentation.md': 'Pricing documentation',
    'inventory_management.md': 'Inventory guide',
  }
  return labels[source] || source
}

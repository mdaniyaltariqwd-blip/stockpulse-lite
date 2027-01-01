import { useEffect, useMemo, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { exportUrl, getJson, postJson } from './api'
import { answerBlocks, compactMoney, money, monthLabel, plainText, shortLabel, sourceLabel } from './format'
import './index.css'

const PAGES = [
  ['overview', 'Overview', 'KPIs and trends'],
  ['products', 'Products', 'Leaders and watchlist'],
  ['countries', 'Countries', 'Where revenue comes from'],
  ['customers', 'Customers', 'Repeat buying'],
  ['tables', 'Tables', 'Search the records'],
  ['estimate', 'Revenue estimate', 'Chronological model'],
  ['assistant', 'Assistant', 'Cited answers'],
  ['report', 'Performance report', 'Findings and export'],
]

const CHART = { accent: '#0f6e56', navy: '#1f4e79', amber: '#b45309', ink: '#17352f' }

function CategoryTick({ x, y, payload, limit = 18 }) {
  const full = String(payload?.value || '')
  return (
    <text x={x} y={y} dy={4} textAnchor="end" fill="#1b2421" fontSize={limit <= 14 ? 10 : 11}>
      <title>{full}</title>
      {shortLabel(full, limit)}
    </text>
  )
}

function productAxis(narrow, compact) {
  if (narrow) return { width: 112, limit: 14 }
  if (compact) return { width: 168, limit: 22 }
  return { width: 196, limit: 26 }
}

function ChartTooltip({ active, payload, label, moneyKeys = [] }) {
  if (!active || !payload?.length) return null
  return (
    <div className="tooltip">
      <strong>{monthLabel(label)}</strong>
      {payload.map((item) => (
        <div key={item.dataKey} style={{ color: item.color }}>
          {item.name}: {moneyKeys.includes(item.dataKey) ? money(item.value) : Number(item.value).toLocaleString()}
        </div>
      ))}
    </div>
  )
}

function DateFilters({ start, end, setStart, setEnd, bounds }) {
  const invalid = start && end && start > end
  return (
    <div className="filters">
      <label>
        Start date
        <input type="date" min={bounds.min} max={bounds.max} value={start} onChange={(e) => setStart(e.target.value)} />
      </label>
      <label>
        End date
        <input type="date" min={bounds.min} max={bounds.max} value={end} onChange={(e) => setEnd(e.target.value)} />
      </label>
      <button className="ghost" type="button" onClick={() => { setStart(bounds.min); setEnd(bounds.max) }}>
        Full range
      </button>
      {invalid && <div className="banner error">Start date must be on or before the end date.</div>}
    </div>
  )
}

function PageHeader({ title, lede, children }) {
  return (
    <div className="topbar">
      <div>
        <h1>{title}</h1>
        <p className="lede">{lede}</p>
      </div>
      {children}
    </div>
  )
}

function Status({ loading, error, empty, emptyText, children }) {
  if (loading) {
    return (
      <div className="state" aria-live="polite">
        <div className="skeleton" style={{ width: '42%', marginBottom: 10 }} />
        <div className="skeleton" style={{ width: '68%' }} />
        <p>Loading figures from the API…</p>
      </div>
    )
  }
  if (error) return <div className="state error">{error}</div>
  if (empty) return <div className="state">{emptyText || 'No rows match this date range or search.'}</div>
  return children
}

function useNarrow(query = '(max-width: 720px)') {
  const [matches, setMatches] = useState(() => window.matchMedia(query).matches)
  useEffect(() => {
    const media = window.matchMedia(query)
    const update = () => setMatches(media.matches)
    update()
    media.addEventListener('change', update)
    return () => media.removeEventListener('change', update)
  }, [query])
  return matches
}

export default function App() {
  const [page, setPage] = useState('overview')
  const [navOpen, setNavOpen] = useState(false)
  const [bounds, setBounds] = useState({ min: '', max: '' })
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [error, setError] = useState('')
  const narrow = useNarrow()
  const compact = useNarrow('(max-width: 1100px)')

  useEffect(() => {
    getJson('/api/meta')
      .then((meta) => {
        setBounds({ min: meta.date_min, max: meta.date_max })
        setStart(meta.date_min)
        setEnd(meta.date_max)
      })
      .catch((err) => setError(err.message))
  }, [])

  useEffect(() => {
    function onKey(event) {
      if (event.key === 'Escape') setNavOpen(false)
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  const range = useMemo(() => ({ start, end }), [start, end])
  const rangeInvalid = Boolean(start && end && start > end)
  const datesReady = Boolean(start && end && start <= end)
  const filterProps = { range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid, narrow, compact }

  function openPage(id) {
    setPage(id)
    setNavOpen(false)
  }

  return (
    <div className={navOpen ? 'shell nav-open' : 'shell'}>
      <header className="mobile-bar">
        <strong>StockPulse Lite</strong>
        <button className="menu-button" type="button" aria-expanded={navOpen} aria-controls="app-nav" onClick={() => setNavOpen((open) => !open)}>
          {navOpen ? 'Close' : 'Menu'}
        </button>
      </header>
      {navOpen && <button className="nav-backdrop" type="button" aria-label="Close navigation" onClick={() => setNavOpen(false)} />}
      <aside className="nav" id="app-nav">
        <div className="brand">
          <strong>StockPulse Lite</strong>
          <span>Retail sales intelligence</span>
        </div>
        {PAGES.map(([id, label, hint]) => (
          <button key={id} className={page === id ? 'active' : ''} onClick={() => openPage(id)}>
            {label}
            <small>{hint}</small>
          </button>
        ))}
      </aside>
      <main className="main">
        <div className="page">
          {error && !bounds.min && <div className="state error">Could not load the date range from the API. {error}</div>}
          {bounds.min && page === 'overview' && <Overview {...filterProps} />}
          {bounds.min && page === 'products' && <Products {...filterProps} />}
          {bounds.min && page === 'countries' && <Countries {...filterProps} />}
          {bounds.min && page === 'customers' && <Customers {...filterProps} />}
          {bounds.min && page === 'tables' && <Tables {...filterProps} />}
          {page === 'estimate' && <Estimate />}
          {page === 'assistant' && <Assistant />}
          {page === 'report' && <Report range={range} datesReady={datesReady} />}
        </div>
      </main>
    </div>
  )
}

function Overview({ range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid, narrow, compact }) {
  const [summary, setSummary] = useState(null)
  const [trends, setTrends] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!datesReady) return
    setLoading(true)
    setError('')
    Promise.all([getJson('/api/summary', range), getJson('/api/trends', range)])
      .then(([kpi, trend]) => {
        setSummary(kpi)
        setTrends(trend.months)
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [range, datesReady])

  return (
    <>
      <PageHeader title="Overview" lede="Gross revenue, orders, and monthly movement for the selected dates. Figures come from the API and are not profit.">
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </PageHeader>
      <Status loading={!rangeInvalid && (loading || !datesReady)} error={rangeInvalid ? 'Start date must be on or before the end date.' : error} empty={!loading && summary && summary.orders === 0}>
        {summary && (
          <>
            <div className="kpis" data-testid="overview-kpis">
              <div className="card kpi"><div className="label">Gross revenue</div><div className="value">{money(summary.revenue)}</div><div className="hint">Quantity × unit price</div></div>
              <div className="card kpi"><div className="label">Orders</div><div className="value">{summary.orders.toLocaleString()}</div><div className="hint">Unique invoices</div></div>
              <div className="card kpi"><div className="label">Units sold</div><div className="value">{summary.units_sold.toLocaleString()}</div><div className="hint">Positive quantities</div></div>
              <div className="card kpi"><div className="label">Average order value</div><div className="value">{money(summary.average_order_value)}</div><div className="hint">Revenue ÷ orders</div></div>
              <div className="card kpi"><div className="label">Active customers</div><div className="value">{summary.active_customers.toLocaleString()}</div><div className="hint">Identified customer IDs</div></div>
            </div>
            <div className="grid-2">
              <div className="card">
                <h3>Monthly revenue</h3>
                <div className="chart">
                  <ResponsiveContainer>
                    <LineChart data={trends} margin={{ top: 8, right: 28, left: 0, bottom: 4 }}>
                      <CartesianGrid stroke="#ece6db" vertical={false} />
                      <XAxis dataKey="year_month" tickFormatter={monthLabel} interval={Math.max(0, Math.ceil(trends.length / (narrow || compact ? 4 : 7)) - 1)} tick={{ fill: '#5d6a64', fontSize: narrow ? 11 : 12 }} />
                      <YAxis tickFormatter={compactMoney} tick={{ fill: '#5d6a64', fontSize: narrow ? 11 : 12 }} width={narrow ? 46 : 58} />
                      <Tooltip content={<ChartTooltip moneyKeys={['revenue']} />} />
                      <Line type="monotone" dataKey="revenue" name="Revenue" stroke={CHART.accent} strokeWidth={2.5} dot={false} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div className="card">
                <h3>Monthly orders</h3>
                <div className="chart">
                  <ResponsiveContainer>
                    <BarChart data={trends} margin={{ top: 8, right: 28, left: 0, bottom: 4 }}>
                      <CartesianGrid stroke="#ece6db" vertical={false} />
                      <XAxis dataKey="year_month" tickFormatter={monthLabel} interval={Math.max(0, Math.ceil(trends.length / (narrow || compact ? 4 : 6)) - 1)} tick={{ fill: '#5d6a64', fontSize: narrow ? 11 : 12 }} />
                      <YAxis tick={{ fill: '#5d6a64', fontSize: narrow ? 11 : 12 }} width={narrow ? 36 : 44} />
                      <Tooltip content={<ChartTooltip />} />
                      <Bar dataKey="orders" name="Orders" fill={CHART.navy} radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
            <div className="banner">{summary.note} Returns in this range: {money(summary.returns_value)}.</div>
          </>
        )}
      </Status>
    </>
  )
}

function Products({ range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid, narrow, compact }) {
  const axis = productAxis(narrow, compact)
  const [top, setTop] = useState([])
  const [watch, setWatch] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!datesReady) return
    setLoading(true)
    setError('')
    Promise.all([
      getJson('/api/products/top', { ...range, limit: 8 }),
      getJson('/api/products/watchlist', { ...range, limit: 10, search }),
    ])
      .then(([topPayload, watchPayload]) => {
        setTop(topPayload.items.map((item) => ({ ...item, label: item.description })))
        setWatch(watchPayload.items)
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [range, datesReady, search])

  return (
    <>
      <PageHeader title="Products" lede="Top revenue products and a watchlist of low performers with at least five orders. This is a review list, not a profit ranking.">
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </PageHeader>
      <div className="toolbar" style={{ marginBottom: 14 }}>
        <input className="search" placeholder="Search the watchlist" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      <Status loading={!rangeInvalid && (loading || !datesReady)} error={rangeInvalid ? 'Start date must be on or before the end date.' : error} empty={!loading && top.length === 0 && watch.length === 0}>
        <div className="grid-2">
          <div className="card">
            <h3>Top products by revenue</h3>
            <div className="chart tall">
              <ResponsiveContainer>
                <BarChart data={top} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
                  <CartesianGrid stroke="#ece6db" horizontal={false} />
                  <XAxis type="number" tickFormatter={compactMoney} tick={{ fill: '#5d6a64', fontSize: 12 }} />
                  <YAxis type="category" dataKey="label" width={axis.width} tick={<CategoryTick limit={axis.limit} />} />
                  <Tooltip content={<ChartTooltip moneyKeys={['revenue']} />} />
                  <Bar dataKey="revenue" name="Revenue" fill={CHART.accent} radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card">
            <h3>Low-performing watchlist</h3>
            {watch.length === 0 ? <div className="state">No watchlist products match this search.</div> : (
              <div className="table-wrap">
                <p className="scroll-hint">Swipe sideways to see every column.</p>
                <table className="watch-table">
                  <thead><tr><th>Product</th><th className="num">Revenue</th><th className="num">Orders</th></tr></thead>
                  <tbody>
                    {watch.map((item) => (
                      <tr key={item.stockcode}><td>{item.description}</td><td className="num">{money(item.revenue)}</td><td className="num">{item.orders}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      </Status>
    </>
  )
}

function Countries({ range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid, narrow }) {
  const countryWidth = narrow ? 100 : 118
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!datesReady) return
    setLoading(true)
    getJson('/api/countries', { ...range, limit: 10 })
      .then((payload) => setItems(payload.items))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [range, datesReady])
  return (
    <>
      <PageHeader title="Countries" lede="Country revenue for the selected dates. The United Kingdom dominates this extract, so other markets should be read against that concentration.">
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </PageHeader>
      <Status loading={!rangeInvalid && (loading || !datesReady)} error={rangeInvalid ? 'Start date must be on or before the end date.' : error} empty={!loading && items.length === 0}>
        <div className="grid-2">
          <div className="card">
            <h3>Top countries by revenue</h3>
            <div className="chart tall">
              <ResponsiveContainer>
                <BarChart data={items} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
                  <CartesianGrid stroke="#ece6db" horizontal={false} />
                  <XAxis type="number" tickFormatter={compactMoney} tick={{ fill: '#5d6a64', fontSize: 12 }} />
                  <YAxis type="category" dataKey="country" width={countryWidth} tick={{ fill: '#1b2421', fontSize: narrow ? 11 : 12 }} />
                  <Tooltip content={<ChartTooltip moneyKeys={['revenue']} />} />
                  <Bar dataKey="revenue" name="Revenue" fill={CHART.accent} radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card">
            <h3>Markets outside the United Kingdom</h3>
            <div className="chart tall">
              <ResponsiveContainer>
                <BarChart data={items.filter((item) => item.country !== 'United Kingdom')} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 4 }}>
                  <CartesianGrid stroke="#ece6db" horizontal={false} />
                  <XAxis type="number" tickFormatter={compactMoney} tick={{ fill: '#5d6a64', fontSize: 12 }} />
                  <YAxis type="category" dataKey="country" width={countryWidth} tick={{ fill: '#1b2421', fontSize: narrow ? 11 : 12 }} />
                  <Tooltip content={<ChartTooltip moneyKeys={['revenue']} />} />
                  <Bar dataKey="revenue" name="Revenue" fill={CHART.navy} radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
        <div className="card" style={{ marginTop: 16 }}>
          <h3>Country totals</h3>
          <p className="scroll-hint">Swipe sideways to see every column.</p>
          <div className="table-wrap">
            <table className="country-table">
              <thead><tr><th>Country</th><th className="num">Revenue</th><th className="num">Orders</th><th className="num">Share</th></tr></thead>
              <tbody>
                {items.map((item) => (
                  <tr key={item.country}>
                    <td>{item.country}</td>
                    <td className="num">{money(item.revenue)}</td>
                    <td className="num">{item.orders.toLocaleString()}</td>
                    <td className="num">{(item.share * 100).toFixed(1)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Status>
    </>
  )
}

function Customers({ range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid, narrow }) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!datesReady) return
    setLoading(true)
    getJson('/api/customers', range)
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [range, datesReady])
  const repeatData = data
    ? [
        { name: 'One-time', customers: data.one_time_customers },
        { name: 'Repeat', customers: data.repeat_customers },
      ]
    : []
  return (
    <>
      <PageHeader title="Customers" lede="Repeat purchase and order-value bands use rows with a customer ID. Sales without an ID stay in the overview totals.">
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </PageHeader>
      <Status loading={!rangeInvalid && (loading || !datesReady)} error={rangeInvalid ? 'Start date must be on or before the end date.' : error} empty={!loading && data && data.identified_customers === 0}>
        {data && (
          <>
            <div className="kpis">
              <div className="card kpi"><div className="label">Identified customers</div><div className="value">{data.identified_customers.toLocaleString()}</div></div>
              <div className="card kpi"><div className="label">Repeat rate</div><div className="value">{(data.repeat_rate * 100).toFixed(1)}%</div></div>
              <div className="card kpi"><div className="label">Median order value</div><div className="value">{money(data.median_order_value)}</div></div>
            </div>
            <div className="grid-2">
              <div className="card">
                <h3>One-time and repeat customers</h3>
                <div className="chart">
                  <ResponsiveContainer>
                    <BarChart data={repeatData} margin={{ top: 8, right: 12, left: 4, bottom: 8 }}>
                      <CartesianGrid stroke="#ece6db" vertical={false} />
                      <XAxis dataKey="name" tick={{ fill: '#5d6a64' }} />
                      <YAxis tick={{ fill: '#5d6a64' }} />
                      <Tooltip content={<ChartTooltip />} />
                      <Bar dataKey="customers" name="Customers" fill={CHART.navy} radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
              <div className="card">
                <h3>Order value bands</h3>
                <div className="chart">
                  <ResponsiveContainer>
                    <BarChart data={data.order_value_bins} margin={{ top: 8, right: 12, left: 4, bottom: 8 }}>
                      <CartesianGrid stroke="#ece6db" vertical={false} />
                      <XAxis dataKey="bin" interval={0} angle={narrow ? -30 : 0} textAnchor={narrow ? 'end' : 'middle'} height={narrow ? 58 : 30} tick={{ fill: '#5d6a64', fontSize: narrow ? 10 : 12 }} />
                      <YAxis tick={{ fill: '#5d6a64' }} />
                      <Tooltip content={<ChartTooltip />} />
                      <Bar dataKey="orders" name="Orders" fill={CHART.accent} radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          </>
        )}
      </Status>
    </>
  )
}

function Tables({ range, start, end, setStart, setEnd, bounds, datesReady, rangeInvalid }) {
  const [tab, setTab] = useState('products')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [payload, setPayload] = useState({ items: [], total: 0 })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!datesReady) return
    setLoading(true)
    const path = tab === 'products' ? '/api/products' : '/api/transactions'
    getJson(path, { ...range, search, page, page_size: 12 })
      .then(setPayload)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [range, datesReady, tab, search, page])

  const lastPage = Math.max(1, Math.ceil((payload.total || 0) / 12))

  return (
    <>
      <PageHeader title="Tables" lede="Search products or transactions. Every row is requested from the API for the current page.">
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </PageHeader>
      <div className="toolbar" style={{ marginBottom: 14 }}>
        <button className={tab === 'products' ? 'primary' : 'ghost'} onClick={() => { setTab('products'); setPage(1); setPayload({ items: [], total: 0 }); setLoading(true) }}>Products</button>
        <button className={tab === 'transactions' ? 'primary' : 'ghost'} onClick={() => { setTab('transactions'); setPage(1); setPayload({ items: [], total: 0 }); setLoading(true) }}>Transactions</button>
        <input className="search" placeholder="Search code, invoice, or description" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} />
      </div>
      <Status loading={!rangeInvalid && (loading || !datesReady)} error={rangeInvalid ? 'Start date must be on or before the end date.' : error} empty={!loading && payload.items.length === 0}>
        <div className="card">
          <p className="scroll-hint">Swipe sideways to see every column.</p>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                {tab === 'products' ? (
                  <tr><th>Code</th><th>Description</th><th className="num">Revenue</th><th className="num">Units</th><th className="num">Orders</th></tr>
                ) : (
                  <tr><th>Invoice</th><th>Product</th><th className="num">Qty</th><th className="num">Revenue</th><th>Country</th><th>Date</th></tr>
                )}
              </thead>
              <tbody>
                {payload.items.map((item, index) => (
                  tab === 'products' ? (
                    <tr key={`${item.stockcode}-${index}`}><td>{item.stockcode}</td><td>{item.description}</td><td className="num">{money(item.revenue)}</td><td className="num">{item.units}</td><td className="num">{item.orders}</td></tr>
                  ) : (
                    <tr key={`${item.invoice}-${item.stockcode}-${index}`}><td>{item.invoice}</td><td>{item.description}</td><td className="num">{item.quantity}</td><td className="num">{money(item.revenue)}</td><td>{item.country}</td><td>{String(item.invoicedate || item.date || '').slice(0, 10)}</td></tr>
                  )
                ))}
              </tbody>
            </table>
          </div>
          <div className="toolbar" style={{ marginTop: 14 }}>
            <button className="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
            <span className="lede">Page {page} of {lastPage} · {payload.total.toLocaleString()} rows</span>
            <button className="ghost" disabled={page >= lastPage} onClick={() => setPage(page + 1)}>Next</button>
          </div>
        </div>
      </Status>
    </>
  )
}

function Estimate() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    getJson('/api/predict')
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])
  return (
    <>
      <PageHeader title="Revenue estimate" lede="Chronological holdout from the saved Linear Regression model. These scores describe later months only and are not a profit forecast." />
      <Status loading={loading} error={error} empty={!loading && !data}>
        {data && (
          <>
            <div className="metrics" data-testid="model-metrics">
              <div className="card metric"><div className="label">MAE</div><div className="value">{data.linear_regression.mae}</div></div>
              <div className="card metric"><div className="label">RMSE</div><div className="value">{data.linear_regression.rmse}</div></div>
              <div className="card metric"><div className="label">R²</div><div className="value">{data.linear_regression.r2}</div></div>
            </div>
            <div className="banner">
              Naive baseline MAE {data.naive_baseline.mae}, RMSE {data.naive_baseline.rmse}, R² {data.naive_baseline.r2}.
              Test months: {data.test_months.join(', ')}. {data.uncertainty}
            </div>
            <div className="card">
              <h3>Chronological holdout by month</h3>
              <div className="chart">
                <ResponsiveContainer>
                  <LineChart data={data.monthly_holdout} margin={{ top: 8, right: 16, left: 4, bottom: 8 }}>
                    <CartesianGrid stroke="#ece6db" vertical={false} />
                    <XAxis dataKey="year_month" tickFormatter={monthLabel} interval="preserveStartEnd" tick={{ fill: '#5d6a64', fontSize: 11 }} />
                    <YAxis tickFormatter={compactMoney} tick={{ fill: '#5d6a64', fontSize: 11 }} width={52} />
                    <Tooltip content={<ChartTooltip moneyKeys={['actual', 'linear_prediction', 'naive_prediction']} />} />
                    <Legend />
                    <Line type="monotone" dataKey="actual" name="Actual" stroke={CHART.ink} strokeWidth={2.5} />
                    <Line type="monotone" dataKey="linear_prediction" name="Linear estimate" stroke={CHART.accent} strokeWidth={2.5} />
                    <Line type="monotone" dataKey="naive_prediction" name="Naive baseline" stroke={CHART.amber} strokeWidth={2.5} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="card" style={{ marginTop: 16 }}>
              <h3>Next-month product estimates</h3>
              <p className="scroll-hint">Swipe sideways to see every column.</p>
              <div className="table-wrap">
                <table className="estimate-table">
                  <thead><tr><th>Product</th><th className="num">Last month</th><th className="num">Estimate</th></tr></thead>
                  <tbody>
                    {data.next_month_products.map((item) => (
                      <tr key={item.stockcode}><td>{item.description}</td><td className="num">{money(item.last_month_revenue)}</td><td className="num">{money(item.predicted_revenue)}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </>
        )}
      </Status>
    </>
  )
}

function Assistant() {
  const [question, setQuestion] = useState('What is total gross revenue?')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const suggestions = [
    'What is total gross revenue?',
    'Which products generated the most revenue?',
    'What does average order value mean?',
  ]

  async function submit(event) {
    event.preventDefault()
    if (!question.trim()) return
    setLoading(true)
    setError('')
    try {
      setResult(await postJson('/api/ask', { question }))
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <PageHeader title="Assistant" lede="Ask about a metric or a retail definition. Figures are calculated by the analytics API. Sources are listed under the answer." />
      <form className="card" onSubmit={submit}>
        <div className="toolbar" style={{ marginBottom: 10 }}>
          {suggestions.map((item) => (
            <button key={item} type="button" className="chip" onClick={() => setQuestion(item)}>{item}</button>
          ))}
        </div>
        <textarea rows={3} style={{ width: '100%' }} value={question} onChange={(e) => setQuestion(e.target.value)} />
        <div className="toolbar" style={{ marginTop: 12 }}>
          <button className="primary" disabled={loading || !question.trim()}>{loading ? 'Asking…' : 'Ask'}</button>
        </div>
      </form>
      {error && <div className="banner error">{error}</div>}
      {loading && <div className="state" style={{ marginTop: 14 }}>Looking up the answer and its sources…</div>}
      {result && !loading && (
        <div className="card" style={{ marginTop: 14 }} data-testid="assistant-answer">
          <div className="answer-panel">
            {answerBlocks(result.answer).map((lines) => (
              lines.length === 1 ? <p key={lines[0]}>{lines[0]}</p> : (
                <div key={lines[0]}>
                  <p>{lines[0]}</p>
                  <ul>{lines.slice(1).map((line) => <li key={line}>{line}</li>)}</ul>
                </div>
              )
            ))}
          </div>
          <h3 style={{ marginTop: 18 }}>Sources</h3>
          <div className="source-grid">
            {result.sources.map((source, index) => (
              <article className="source-card" key={`${source.source}-${index}`}>
                <strong>{sourceLabel(source.source)}</strong>
                <p>{plainText(source.snippet)}</p>
              </article>
            ))}
          </div>
        </div>
      )}
    </>
  )
}

function ReportBody({ markdown }) {
  const blocks = []
  const lines = markdown.split('\n')
  let table = []
  const flushTable = () => {
    if (!table.length) return
    const rows = table.filter((line) => !/^\|\s*-/.test(line)).map((line) => line.split('|').slice(1, -1).map((cell) => cell.trim()))
    blocks.push({ type: 'table', rows })
    table = []
  }
  lines.forEach((line) => {
    if (line.startsWith('|')) {
      table.push(line)
      return
    }
    flushTable()
    if (line.startsWith('## ')) blocks.push({ type: 'h2', text: line.slice(3) })
    else if (line.startsWith('# ')) blocks.push({ type: 'h1', text: line.slice(2) })
    else if (line.startsWith('- ')) blocks.push({ type: 'li', text: line.slice(2) })
    else if (line.trim()) blocks.push({ type: 'p', text: line })
  })
  flushTable()
  return (
    <div className="report">
      {blocks.map((block, index) => {
        if (block.type === 'h1') return <h2 key={index}>{block.text}</h2>
        if (block.type === 'h2') return <h3 key={index}>{block.text}</h3>
        if (block.type === 'table') {
          return (
            <div key={index}>
              <p className="scroll-hint">Swipe sideways to see every column.</p>
              <div className="table-wrap">
                <table>
                  <thead><tr>{block.rows[0]?.map((cell, cellIndex) => <th key={cell} className={cellIndex > 1 ? 'num' : ''}>{cell}</th>)}</tr></thead>
                  <tbody>
                    {block.rows.slice(1).map((row, rowIndex) => (
                      <tr key={rowIndex}>{row.map((cell, cellIndex) => <td key={cellIndex} className={cellIndex > 1 ? 'num' : ''}>{cell}</td>)}</tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )
        }
        if (block.type === 'li') return <p className="report-item" key={index}>{plainText(block.text)}</p>
        return <p key={index}>{plainText(block.text)}</p>
      })}
    </div>
  )
}

function Report({ range, datesReady }) {
  const [markdown, setMarkdown] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  useEffect(() => {
    getJson('/api/reports/performance')
      .then((payload) => setMarkdown(payload.markdown))
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])
  return (
    <>
      <PageHeader title="Performance report" lede="Evidence-backed product findings from the cleaned sales file. Export uses the dates currently selected on the other pages.">
        <a className="primary" href={datesReady ? exportUrl(range) : undefined} style={{ textDecoration: 'none' }}>Export CSV</a>
      </PageHeader>
      <Status loading={loading} error={error} empty={!loading && !markdown}>
        <div className="card"><ReportBody markdown={markdown} /></div>
      </Status>
    </>
  )
}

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
import './index.css'

const PAGES = [
  ['overview', 'Overview'],
  ['products', 'Products'],
  ['countries', 'Countries'],
  ['customers', 'Customers'],
  ['tables', 'Tables'],
  ['estimate', 'Revenue estimate'],
  ['assistant', 'Assistant'],
  ['report', 'Performance report'],
]

function money(value) {
  return `£${Number(value || 0).toLocaleString(undefined, { maximumFractionDigits: 0 })}`
}

function DateFilters({ start, end, setStart, setEnd, bounds }) {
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
    </div>
  )
}

export default function App() {
  const [page, setPage] = useState('overview')
  const [bounds, setBounds] = useState({ min: '', max: '' })
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    getJson('/api/meta')
      .then((meta) => {
        setBounds({ min: meta.date_min, max: meta.date_max })
        setStart(meta.date_min)
        setEnd(meta.date_max)
      })
      .catch((err) => setError(err.message))
  }, [])

  const range = useMemo(() => ({ start, end }), [start, end])

  return (
    <div className="shell">
      <aside className="nav">
        <div className="brand">
          StockPulse Lite
          <span>Sales intelligence</span>
        </div>
        {PAGES.map(([id, label]) => (
          <button key={id} className={page === id ? 'active' : ''} onClick={() => setPage(id)}>
            {label}
          </button>
        ))}
      </aside>
      <main className="main">
        {error && <div className="error">{error}</div>}
        {page === 'overview' && <Overview range={range} start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />}
        {page === 'products' && <Products range={range} start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />}
        {page === 'countries' && <Countries range={range} start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />}
        {page === 'customers' && <Customers range={range} start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />}
        {page === 'tables' && <Tables range={range} start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />}
        {page === 'estimate' && <Estimate />}
        {page === 'assistant' && <Assistant />}
        {page === 'report' && <Report range={range} />}
      </main>
    </div>
  )
}

function Overview({ range, start, end, setStart, setEnd, bounds }) {
  const [summary, setSummary] = useState(null)
  const [trends, setTrends] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    if (!start || !end) return
    setError('')
    Promise.all([getJson('/api/summary', range), getJson('/api/trends', range)])
      .then(([kpi, trend]) => {
        setSummary(kpi)
        setTrends(trend.months)
      })
      .catch((err) => setError(err.message))
  }, [range, start, end])

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Overview</h1>
          <div className="muted">KPIs and trends loaded from the FastAPI backend. Gross revenue only, not profit.</div>
        </div>
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </div>
      {error && <div className="error">{error}</div>}
      {summary && (
        <div className="kpis" data-testid="overview-kpis">
          <div className="card"><div className="label">Gross revenue</div><div className="value">{money(summary.revenue)}</div></div>
          <div className="card"><div className="label">Orders</div><div className="value">{summary.orders.toLocaleString()}</div></div>
          <div className="card"><div className="label">Units sold</div><div className="value">{summary.units_sold.toLocaleString()}</div></div>
          <div className="card"><div className="label">Average order value</div><div className="value">{money(summary.average_order_value)}</div></div>
          <div className="card"><div className="label">Active customers</div><div className="value">{summary.active_customers.toLocaleString()}</div></div>
        </div>
      )}
      <div className="grid-2">
        <div className="card">
          <h3>Monthly revenue</h3>
          <div className="chart">
            <ResponsiveContainer>
              <LineChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year_month" interval={3} angle={-30} textAnchor="end" height={50} />
                <YAxis tickFormatter={(value) => `${Math.round(value / 1000)}k`} />
                <Tooltip />
                <Line type="monotone" dataKey="revenue" stroke="#0f6e6b" dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <h3>Monthly orders</h3>
          <div className="chart">
            <ResponsiveContainer>
              <BarChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis dataKey="year_month" hide={trends.length > 14} />
                <YAxis />
                <Tooltip />
                <Bar dataKey="orders" fill="#1f4e79" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
      {summary && <div className="note">{summary.note} Returns value in this range: {money(summary.returns_value)}.</div>}
    </>
  )
}

function Products({ range, start, end, setStart, setEnd, bounds }) {
  const [top, setTop] = useState([])
  const [watch, setWatch] = useState([])
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    if (!start || !end) return
    Promise.all([
      getJson('/api/products/top', { ...range, limit: 10 }),
      getJson('/api/products/watchlist', { ...range, limit: 10, search }),
    ])
      .then(([topPayload, watchPayload]) => {
        setTop(topPayload.items.map((item) => ({ ...item, label: item.description.slice(0, 28) })))
        setWatch(watchPayload.items)
      })
      .catch((err) => setError(err.message))
  }, [range, start, end, search])

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Products</h1>
          <div className="muted">Top products and the low-performing watchlist come from the analytics API.</div>
        </div>
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </div>
      {error && <div className="error">{error}</div>}
      <div className="toolbar">
        <input className="search" placeholder="Search watchlist" value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>
      <div className="grid-2">
        <div className="card">
          <h3>Top products by revenue</h3>
          <div className="chart">
            <ResponsiveContainer>
              <BarChart data={top} layout="vertical" margin={{ left: 8, right: 12 }}>
                <CartesianGrid strokeDasharray="3 3" />
                <XAxis type="number" />
                <YAxis type="category" dataKey="label" width={150} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="revenue" fill="#0f6e6b" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <h3>Low-performing watchlist</h3>
          <table>
            <thead><tr><th>Product</th><th>Revenue</th><th>Orders</th></tr></thead>
            <tbody>
              {watch.map((item) => (
                <tr key={item.stockcode}><td>{item.description}</td><td>{money(item.revenue)}</td><td>{item.orders}</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </>
  )
}

function Countries({ range, start, end, setStart, setEnd, bounds }) {
  const [items, setItems] = useState([])
  useEffect(() => {
    if (!start || !end) return
    getJson('/api/countries', { ...range, limit: 10 }).then((payload) => setItems(payload.items))
  }, [range, start, end])
  return (
    <>
      <div className="topbar">
        <div>
          <h1>Countries</h1>
          <div className="muted">Country revenue is calculated by the backend for the selected dates.</div>
        </div>
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </div>
      <div className="card">
        <div className="chart">
          <ResponsiveContainer>
            <BarChart data={items}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="country" interval={0} angle={-20} textAnchor="end" height={70} />
              <YAxis />
              <Tooltip />
              <Bar dataKey="revenue" fill="#0f6e6b" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </>
  )
}

function Customers({ range, start, end, setStart, setEnd, bounds }) {
  const [data, setData] = useState(null)
  useEffect(() => {
    if (!start || !end) return
    getJson('/api/customers', range).then(setData)
  }, [range, start, end])
  const repeatData = data
    ? [
        { name: 'One-time', customers: data.one_time_customers },
        { name: 'Repeat', customers: data.repeat_customers },
      ]
    : []
  return (
    <>
      <div className="topbar">
        <div>
          <h1>Customers</h1>
          <div className="muted">Repeat purchase and order-value analysis uses identified customer IDs only.</div>
        </div>
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </div>
      {data && (
        <>
          <div className="kpis">
            <div className="card"><div className="label">Identified customers</div><div className="value">{data.identified_customers.toLocaleString()}</div></div>
            <div className="card"><div className="label">Repeat rate</div><div className="value">{(data.repeat_rate * 100).toFixed(1)}%</div></div>
            <div className="card"><div className="label">Median order value</div><div className="value">{money(data.median_order_value)}</div></div>
          </div>
          <div className="grid-2">
            <div className="card">
              <h3>One-time vs repeat</h3>
              <div className="chart">
                <ResponsiveContainer>
                  <BarChart data={repeatData}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="customers" fill="#1f4e79" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
            <div className="card">
              <h3>Order value bands</h3>
              <div className="chart">
                <ResponsiveContainer>
                  <BarChart data={data.order_value_bins}>
                    <CartesianGrid strokeDasharray="3 3" />
                    <XAxis dataKey="bin" />
                    <YAxis />
                    <Tooltip />
                    <Bar dataKey="orders" fill="#0f6e6b" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </>
  )
}

function Tables({ range, start, end, setStart, setEnd, bounds }) {
  const [tab, setTab] = useState('products')
  const [search, setSearch] = useState('')
  const [page, setPage] = useState(1)
  const [payload, setPayload] = useState({ items: [], total: 0 })

  useEffect(() => {
    if (!start || !end) return
    const path = tab === 'products' ? '/api/products' : '/api/transactions'
    getJson(path, { ...range, search, page, page_size: 12 }).then(setPayload)
  }, [range, start, end, tab, search, page])

  return (
    <>
      <div className="topbar">
        <div>
          <h1>Searchable tables</h1>
          <div className="muted">Product and transaction rows are requested from the API, not stored in the dashboard.</div>
        </div>
        <DateFilters start={start} end={end} setStart={setStart} setEnd={setEnd} bounds={bounds} />
      </div>
      <div className="toolbar">
        <button className={tab === 'products' ? 'primary' : 'ghost'} onClick={() => { setTab('products'); setPage(1) }}>Products</button>
        <button className={tab === 'transactions' ? 'primary' : 'ghost'} onClick={() => { setTab('transactions'); setPage(1) }}>Transactions</button>
        <input className="search" placeholder="Search" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1) }} />
      </div>
      <div className="card">
        <table>
          <thead>
            {tab === 'products' ? (
              <tr><th>Code</th><th>Description</th><th>Revenue</th><th>Units</th><th>Orders</th></tr>
            ) : (
              <tr><th>Invoice</th><th>Product</th><th>Qty</th><th>Revenue</th><th>Country</th><th>Date</th></tr>
            )}
          </thead>
          <tbody>
            {payload.items.map((item, index) => (
              tab === 'products' ? (
                <tr key={`${item.stockcode}-${index}`}><td>{item.stockcode}</td><td>{item.description}</td><td>{money(item.revenue)}</td><td>{item.units}</td><td>{item.orders}</td></tr>
              ) : (
                <tr key={`${item.invoice}-${item.stockcode}-${index}`}><td>{item.invoice}</td><td>{item.description}</td><td>{item.quantity}</td><td>{money(item.revenue)}</td><td>{item.country}</td><td>{item.invoicedate.slice(0, 10)}</td></tr>
              )
            ))}
          </tbody>
        </table>
        <div className="toolbar" style={{ marginTop: 12 }}>
          <button className="ghost" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="muted">Page {page} · {payload.total.toLocaleString()} rows</span>
          <button className="ghost" onClick={() => setPage(page + 1)}>Next</button>
        </div>
      </div>
    </>
  )
}

function Estimate() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    getJson('/api/predict').then(setData).catch((err) => setError(err.message))
  }, [])
  return (
    <>
      <div className="topbar">
        <div>
          <h1>Revenue estimate</h1>
          <div className="muted">Chronological holdout from the saved Linear Regression model. These figures are not hardcoded.</div>
        </div>
      </div>
      {error && <div className="error">{error}</div>}
      {data && (
        <>
          <div className="metrics" data-testid="model-metrics">
            <div className="card"><div className="label">MAE</div><div className="value">{data.linear_regression.mae}</div></div>
            <div className="card"><div className="label">RMSE</div><div className="value">{data.linear_regression.rmse}</div></div>
            <div className="card"><div className="label">R²</div><div className="value">{data.linear_regression.r2}</div></div>
          </div>
          <div className="note">
            Naive baseline MAE {data.naive_baseline.mae}, RMSE {data.naive_baseline.rmse}, R² {data.naive_baseline.r2}.
            Test months: {data.test_months.join(', ')}. {data.uncertainty}
          </div>
          <div className="card">
            <h3>Chronological holdout by month</h3>
            <div className="chart">
              <ResponsiveContainer>
                <LineChart data={data.monthly_holdout}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="year_month" />
                  <YAxis tickFormatter={(value) => `${Math.round(value / 1000)}k`} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="actual" stroke="#12343b" />
                  <Line type="monotone" dataKey="linear_prediction" stroke="#0f6e6b" />
                  <Line type="monotone" dataKey="naive_prediction" stroke="#b45309" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
          <div className="card" style={{ marginTop: 14 }}>
            <h3>Next-month product estimates</h3>
            <table>
              <thead><tr><th>Product</th><th>Last month</th><th>Estimate</th></tr></thead>
              <tbody>
                {data.next_month_products.map((item) => (
                  <tr key={item.stockcode}><td>{item.description}</td><td>{money(item.last_month_revenue)}</td><td>{money(item.predicted_revenue)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  )
}

function Assistant() {
  const [question, setQuestion] = useState('What is total gross revenue?')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  async function submit(event) {
    event.preventDefault()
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
      <div className="topbar">
        <div>
          <h1>Retail assistant</h1>
          <div className="muted">Metric questions call the analytics API. Knowledge answers cite FAISS sources.</div>
        </div>
      </div>
      <form className="card" onSubmit={submit}>
        <textarea rows={3} style={{ width: '100%' }} value={question} onChange={(e) => setQuestion(e.target.value)} />
        <div className="toolbar" style={{ marginTop: 10 }}>
          <button className="primary" disabled={loading}>{loading ? 'Asking…' : 'Ask'}</button>
        </div>
      </form>
      {error && <div className="error">{error}</div>}
      {result && (
        <div className="card" style={{ marginTop: 14 }} data-testid="assistant-answer">
          <div className="answer">{result.answer}</div>
          <div className="sources">
            <strong>Sources</strong>
            {result.sources.map((source, index) => (
              <div className="source" key={`${source.source}-${index}`}>
                <div>{source.source}</div>
                <div className="muted">{source.snippet}</div>
              </div>
            ))}
          </div>
        </div>
      )}
    </>
  )
}

function Report({ range }) {
  const [markdown, setMarkdown] = useState('')
  useEffect(() => {
    getJson('/api/reports/performance').then((payload) => setMarkdown(payload.markdown))
  }, [])
  return (
    <>
      <div className="topbar">
        <div>
          <h1>Product performance report</h1>
          <div className="muted">Evidence-backed findings. Export the CSV summary for the selected dates.</div>
        </div>
        <a className="primary" href={exportUrl(range)} style={{ textDecoration: 'none' }}>Export CSV</a>
      </div>
      <div className="card answer">{markdown}</div>
    </>
  )
}

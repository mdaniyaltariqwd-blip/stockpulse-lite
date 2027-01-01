# StockPulse Lite frontend

React + Recharts dashboard. It reads every KPI, chart, table, estimate, and assistant answer from the FastAPI backend.

```bash
npm install
npm run dev
```

Set `VITE_API_URL` when the API is not served from the same origin. For local Vite, `/api` is proxied to `http://127.0.0.1:8000`.

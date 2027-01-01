# StockPulse Lite

Small-business sales intelligence for the Online Retail II transactions: cleaned sales, exploratory charts, a React dashboard, chronological revenue estimates, and a cited retail assistant.

This repository completes the semester project from the public student repo [mariyumfatimadev-hue/Stock_pulse-lite](https://github.com/mariyumfatimadev-hue/Stock_pulse-lite). Useful cleaning rules, KPI definitions, and the no-profit guardrail were carried forward. The dashboard, Docker image, LangChain/FAISS assistant, and analytics APIs were rebuilt so a fresh clone can run.

## Problem

A gift retailer needs to see revenue, strong and weak products, country and customer patterns, and a cautious estimate of future product revenue. Online Retail II has no cost, stock-on-hand, or profit columns, so StockPulse Lite reports **gross revenue** and audit counts only.

## Dataset

- Kaggle: [Online Retail II UCI](https://www.kaggle.com/datasets/mashlyn/online-retail-ii-uci)
- Public UCI mirror used by the download script: [dataset 502](https://archive.ics.uci.edu/dataset/502/online+retail+ii)
- Citation: Chen, D. (2012). Online Retail II. UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D
- Expected local file: `data/online_retail_II.csv` (gitignored)

## Cleaning rules

Pandas and NumPy apply the rules in `reports/cleaning_rules.md`.

- Exact duplicates are removed.
- **Revenue = quantity × unit price** on rows with quantity > 0 and price > 0.
- **Cancelled invoices** (`Invoice` starts with `C`) and **negative quantities** are excluded from gross sales and stored in the returns audit.
- Net merchandise revenue = gross sales revenue − absolute return value.
- Missing customer IDs stay in sales totals and are excluded from repeat-customer metrics.
- Fee codes such as postage are excluded from product rankings.
- IQR revenue outliers are flagged and kept, because wholesale orders are real.

## Features

- Overview KPIs: revenue, orders, units sold, average order value, active customers
- Date filters on trends, products, countries, customers, and tables
- Top products, low-performing watchlist, and country comparison
- Repeat-customer and order-value analysis
- Searchable product and transaction tables
- Revenue-estimation page with chronological MAE, RMSE, and R²
- RAG assistant with source citations; metric questions call the analytics API
- Product performance report and exportable CSV summary

## Architecture

- `scripts/` downloads, cleans, charts, trains, and writes reports
- `backend/` FastAPI analytics, prediction, and LangChain + FAISS assistant
- `frontend/` React + Recharts dashboard that calls those APIs
- `backend/Dockerfile` packages the API

No dashboard number is hardcoded. If processed data is missing, the API returns 503.

## Setup

Python 3.12 and Node 22 are enough for local use.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/download_data.py
python scripts/prepare_all.py

PYTHONPATH=. uvicorn backend.app.main:app --reload --port 8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. The Vite dev server proxies `/api` to the backend.

Optional: copy `.env.example` to `.env`. The assistant works without an API key. If `OPENAI_API_KEY` is set, answers can be rewritten by that model. Never commit a real key.

## Docker backend

```bash
python scripts/download_data.py
python scripts/prepare_all.py
docker compose up --build
```

The API listens on port 8000. The first assistant question downloads the MiniLM embedding model if it is not already cached.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/health` | Liveness |
| GET | `/api/summary` | KPIs, optional `start` and `end` |
| GET | `/api/trends` | Monthly revenue, orders, AOV |
| GET | `/api/products/top` | Top products by revenue or quantity |
| GET | `/api/products/watchlist` | Low performers with at least five orders |
| GET | `/api/products` | Searchable product table |
| GET | `/api/countries` | Country comparison |
| GET | `/api/customers` | Repeat rate and order-value bands |
| GET | `/api/transactions` | Searchable transaction table |
| GET | `/api/predict` | Saved model metrics and product estimates |
| GET | `/api/reports/performance` | Product performance report |
| GET | `/api/export/summary.csv` | CSV export |
| POST | `/api/ask` | Assistant |

## Model results

Linear Regression estimates **product-month gross revenue** from prior-month sales, a 12-month lag, units, orders, a 3-month rolling mean, and the month index.

- Split: chronological. Train through 2011-08. Test on 2011-09, 2011-10, and 2011-11.
- December 2011 is excluded because the extract ends on 9 December.
- Linear Regression: MAE 198.54, RMSE 658.52, R² 0.5592
- Naive previous-month baseline: MAE 211.00, RMSE 668.10, R² 0.5463

The linear model is slightly better than the naive baseline on this holdout. Product revenue is still persistent, and November remains under-predicted. These scores describe three later months only. They are not profit forecasts.

## Screenshots

Redesigned overview with KPIs and monthly charts loaded from the backend:

![Overview KPIs](docs/screenshots/overview.png)

Chronological revenue estimate with MAE, RMSE, and R²:

![Revenue estimate](docs/screenshots/estimate.png)

Assistant answer for a metric question, with sources:

![Assistant citations](docs/screenshots/assistant.png)

Products and the low-performing watchlist:

![Products](docs/screenshots/products.png)

EDA charts and written findings are in `reports/figures/` and `reports/eda_findings.md`.

## Render deployment steps

Do not treat this README as a live deployment. When you are ready:

1. Push this repository to GitHub.
2. On Render, create a **Web Service** from the repo.
   - Runtime: Docker
   - Dockerfile path: `backend/Dockerfile`
   - Root directory: repository root
   - Health check: `/health`
   - Environment: `CORS_ORIGINS=https://YOUR-FRONTEND.onrender.com`
3. The container downloads and prepares Online Retail II on first start if processed files are absent. Give the service enough disk and memory for the embedding model.
4. Create a Render **Static Site** for the frontend.
   - Root directory: `frontend`
   - Build command: `npm install && npm run build`
   - Publish directory: `dist`
   - Environment: `VITE_API_URL=https://YOUR-BACKEND.onrender.com`
5. Redeploy the static site after the backend URL is known, then confirm the dashboard KPIs load from the live API.

## Team

Original public student repository: [mariyumfatimadev-hue/Stock_pulse-lite](https://github.com/mariyumfatimadev-hue/Stock_pulse-lite), with contributions from `mariyumfatimadev-hue` and `SeharNasir07`.

## Technologies

Python, Pandas, NumPy, Matplotlib, Seaborn, scikit-learn, FastAPI, LangChain, HuggingFace embeddings, FAISS, React, Recharts, Docker.

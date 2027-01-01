from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from backend.app import analytics
from backend.app.config import CORS_ORIGINS, REPORTS_DIR
from backend.app.ml_service import prediction_payload
from backend.app.rag import ask
from backend.app.store import cleaning_summary

app = FastAPI(
    title="StockPulse Lite API",
    description="Retail sales analytics, chronological revenue estimates, and a cited RAG assistant.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS or ["*"],
    allow_origin_regex=r"https://.*\.onrender\.com",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)


def _dates(start: str | None, end: str | None) -> tuple[str | None, str | None]:
    return start or None, end or None


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/meta")
def meta() -> dict[str, Any]:
    summary = cleaning_summary()
    return {
        "dataset": "Online Retail II",
        "date_min": summary["date_min"][:10],
        "date_max": summary["date_max"][:10],
        "metric_basis": "gross_revenue_no_cogs",
        "cleaning": {
            "raw_rows": summary["raw_rows"],
            "product_sales_rows": summary["product_sales_rows"],
            "returns_treatment": summary["returns_treatment"],
            "revenue_definition": summary["revenue_definition"],
        },
        "note": "Profit is not calculated because the dataset has no cost field.",
    }


@app.get("/api/summary")
def summary(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    return analytics.summary(*_dates(start, end))


@app.get("/api/trends")
def trends(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    return analytics.trends(*_dates(start, end))


@app.get("/api/products/top")
def products_top(
    start: str | None = None,
    end: str | None = None,
    limit: int = Query(default=10, ge=1, le=50),
    by: str = Query(default="revenue", pattern="^(revenue|quantity)$"),
) -> dict[str, Any]:
    return analytics.product_rankings(start, end, limit=limit, by=by, ascending=False)


@app.get("/api/products/watchlist")
def products_watchlist(
    start: str | None = None,
    end: str | None = None,
    limit: int = Query(default=15, ge=1, le=100),
    search: str | None = None,
    min_orders: int = Query(default=5, ge=1, le=50),
) -> dict[str, Any]:
    return analytics.watchlist(start, end, limit=limit, search=search, min_orders=min_orders)


@app.get("/api/products")
def products_table(
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
) -> dict[str, Any]:
    return analytics.product_table(start, end, search=search, page=page, page_size=page_size)


@app.get("/api/countries")
def countries(
    start: str | None = None,
    end: str | None = None,
    limit: int = Query(default=15, ge=1, le=50),
) -> dict[str, Any]:
    return analytics.countries(start, end, limit=limit)


@app.get("/api/customers")
def customers(start: str | None = None, end: str | None = None) -> dict[str, Any]:
    return analytics.customers(start, end)


@app.get("/api/transactions")
def transactions(
    start: str | None = None,
    end: str | None = None,
    search: str | None = None,
    country: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
) -> dict[str, Any]:
    return analytics.transactions(start, end, search=search, country=country, page=page, page_size=page_size)


@app.get("/api/predict")
def predict(limit: int = Query(default=15, ge=1, le=50)) -> dict[str, Any]:
    return prediction_payload(limit=limit)


@app.get("/api/reports/performance")
def performance_report() -> dict[str, str]:
    path = REPORTS_DIR / "product_performance.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="Product performance report has not been generated.")
    return {"markdown": path.read_text(encoding="utf-8")}


@app.get("/api/reports/eda")
def eda_report() -> dict[str, str]:
    path = REPORTS_DIR / "eda_findings.md"
    if not path.exists():
        raise HTTPException(status_code=404, detail="EDA findings have not been generated.")
    return {"markdown": path.read_text(encoding="utf-8")}


@app.get("/api/export/summary.csv")
def export_summary(start: str | None = None, end: str | None = None) -> StreamingResponse:
    kpis = analytics.summary(start, end)
    top = analytics.product_rankings(start, end, limit=20)
    watch = analytics.watchlist(start, end, limit=20)
    countries_payload = analytics.countries(start, end, limit=20)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["section", "name", "revenue", "orders", "units", "extra"])
    writer.writerow(["kpi", "gross_revenue", kpis["revenue"], kpis["orders"], kpis["units_sold"], kpis["average_order_value"]])
    writer.writerow(["kpi", "active_customers", "", "", "", kpis["active_customers"]])
    writer.writerow(["kpi", "returns_value", kpis["returns_value"], "", "", "not profit"])
    for item in top["items"]:
        writer.writerow(["top_product", item["description"], item["revenue"], item["orders"], item["units"], item["stockcode"]])
    for item in watch["items"]:
        writer.writerow(["watchlist", item["description"], item["revenue"], item["orders"], item["units"], item["stockcode"]])
    for item in countries_payload["items"]:
        writer.writerow(["country", item["country"], item["revenue"], item["orders"], item["units"], item["share"]])

    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=stockpulse_summary.csv"},
    )


@app.post("/api/ask")
def ask_question(payload: AskRequest) -> dict[str, Any]:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="question cannot be empty.")
    return ask(question)

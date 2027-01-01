from __future__ import annotations

import os
import re
from functools import lru_cache
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.app import analytics
from backend.app.config import EMBEDDING_MODEL, FAISS_DIR, KNOWLEDGE_DIR, OPENAI_API_KEY, OPENAI_MODEL
from backend.app.ml_service import prediction_payload

METRIC_PATTERNS = re.compile(
    r"\b(revenue|sales|orders?|aov|average order|units?|customers?|repeat|country|countries|"
    r"product|products|watchlist|top|most|least|total|kpi|forecast|predict|estimate|quarter|"
    r"month|how much|how many|ranking|best[- ]selling)\b",
    re.IGNORECASE,
)


@lru_cache(maxsize=1)
def embeddings() -> HuggingFaceEmbeddings:
    return HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)


def _load_documents() -> list[Document]:
    docs: list[Document] = []
    for path in sorted(KNOWLEDGE_DIR.glob("*.md")):
        docs.append(Document(page_content=path.read_text(encoding="utf-8"), metadata={"source": path.name}))
    return docs


@lru_cache(maxsize=1)
def vectorstore() -> FAISS:
    FAISS_DIR.mkdir(parents=True, exist_ok=True)
    index_file = FAISS_DIR / "index.faiss"
    if index_file.exists():
        return FAISS.load_local(str(FAISS_DIR), embeddings(), allow_dangerous_deserialization=True)

    splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=80)
    chunks = splitter.split_documents(_load_documents())
    store = FAISS.from_documents(chunks, embeddings())
    store.save_local(str(FAISS_DIR))
    return store


def retrieve(question: str, k: int = 4) -> list[dict[str, Any]]:
    hits = vectorstore().similarity_search_with_score(question, k=k)
    results = []
    for doc, score in hits:
        results.append(
            {
                "source": doc.metadata.get("source", "knowledge_base"),
                "snippet": doc.page_content.strip(),
                "score": round(float(score), 4),
            }
        )
    return results


def is_metric_question(question: str) -> bool:
    return bool(METRIC_PATTERNS.search(question))


def _quarter_bounds() -> tuple[str, str, str]:
    # Dataset ends 9 Dec 2011, so "this quarter" is interpreted as the last complete quarter in the extract: 2011 Q4 to date, or Q3 if we want complete months.
    return "2011-10-01", "2011-12-09", "2011 Q4 (1 Oct 2011 to 9 Dec 2011, the last quarter in Online Retail II)"


def analytics_answer(question: str) -> dict[str, Any]:
    q = question.lower()
    sources = [{"source": "analytics API", "snippet": "Figures calculated from cleaned Online Retail II sales.", "score": 0.0}]
    if any(word in q for word in ["watchlist", "low-performing", "low performing", "slow"]):
        data = analytics.watchlist(limit=5)
        lines = [
            f"{item['description']} ({item['stockcode']}): £{item['revenue']:,.2f} from {item['orders']} orders"
            for item in data["items"]
        ]
        answer = "Lowest-revenue watchlist products with at least five orders:\n" + "\n".join(lines)
        sources.append({"source": "GET /api/products/watchlist", "snippet": data["rule"], "score": 0.0})
        return {"answer": answer, "analytics": data, "sources": sources}
    if "country" in q or "countries" in q:
        data = analytics.countries(limit=5)
        lines = [f"{item['country']}: £{item['revenue']:,.2f} ({item['share']*100:.1f}%)" for item in data["items"]]
        answer = "Top countries by gross revenue:\n" + "\n".join(lines)
        sources.append({"source": "GET /api/countries", "snippet": "Country totals from cleaned product sales.", "score": 0.0})
        return {"answer": answer, "analytics": data, "sources": sources}
    if "repeat" in q or "customer" in q:
        data = analytics.customers()
        answer = (
            f"Identified customers: {data['identified_customers']:,}. "
            f"Repeat customers: {data['repeat_customers']:,}. "
            f"Repeat rate: {data['repeat_rate']*100:.1f}%."
        )
        sources.append({"source": "GET /api/customers", "snippet": data["note"], "score": 0.0})
        return {"answer": answer, "analytics": data, "sources": sources}
    if any(word in q for word in ["forecast", "predict", "estimate", "mae", "rmse", "r2"]):
        data = prediction_payload(limit=5)
        lr = data["linear_regression"]
        answer = (
            f"Chronological Linear Regression for product-month gross revenue: "
            f"MAE {lr['mae']}, RMSE {lr['rmse']}, R² {lr['r2']}. "
            f"Naive baseline MAE {data['naive_baseline']['mae']}, RMSE {data['naive_baseline']['rmse']}. "
            f"{data['uncertainty']}"
        )
        sources.append({"source": "GET /api/predict", "snippet": "Holdout metrics from the saved chronological model.", "score": 0.0})
        return {"answer": answer, "analytics": data, "sources": sources}
    if any(word in q for word in ["product", "products", "top", "most", "best"]):
        start = end = None
        label = "the full cleaned period"
        if "quarter" in q:
            start, end, label = _quarter_bounds()
        data = analytics.product_rankings(start=start, end=end, limit=5, by="revenue")
        lines = [f"{item['description']}: £{item['revenue']:,.2f}" for item in data["items"]]
        answer = f"Products with the most gross revenue in {label}:\n" + "\n".join(lines)
        sources.append({"source": "GET /api/products/top", "snippet": "Product revenue ranking from cleaned sales.", "score": 0.0})
        return {"answer": answer, "analytics": data, "sources": sources}

    data = analytics.summary()
    answer = (
        f"Gross revenue is £{data['revenue']:,.2f} across {data['orders']:,} orders, "
        f"{data['units_sold']:,} units, average order value £{data['average_order_value']:,.2f}, "
        f"and {data['active_customers']:,} active customers. {data['note']}"
    )
    sources.append({"source": "GET /api/summary", "snippet": "Overview KPIs from cleaned product sales.", "score": 0.0})
    return {"answer": answer, "analytics": data, "sources": sources}


def _compose_knowledge_answer(question: str, passages: list[dict[str, Any]]) -> str:
    if not passages:
        return "I could not find a matching passage in the retail knowledge base."
    bullets = []
    for item in passages[:3]:
        snippet = " ".join(item["snippet"].split())
        bullets.append(f"{snippet} [{item['source']}]")
    return " ".join(bullets)


def _maybe_llm(question: str, draft: str, passages: list[dict[str, Any]]) -> str:
    if not OPENAI_API_KEY:
        return draft
    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(model=OPENAI_MODEL, temperature=0)
        context = "\n\n".join(f"{p['source']}: {p['snippet']}" for p in passages)
        prompt = (
            "You are a retail analytics assistant. Use only the draft facts and cited passages. "
            "Do not invent figures or profit. Keep source names in the answer.\n\n"
            f"Question: {question}\n\nDraft:\n{draft}\n\nPassages:\n{context}"
        )
        return llm.invoke(prompt).content
    except Exception:
        return draft


def ask(question: str) -> dict[str, Any]:
    passages = retrieve(question)
    sources = [{"source": p["source"], "snippet": p["snippet"][:280], "score": p["score"]} for p in passages]
    used_analytics = False
    analytics_payload = None

    if is_metric_question(question):
        computed = analytics_answer(question)
        draft = computed["answer"]
        sources = computed["sources"] + sources
        analytics_payload = computed["analytics"]
        used_analytics = True
        if passages:
            draft += "\n\nDefinition context: " + _compose_knowledge_answer(question, passages)
    else:
        draft = _compose_knowledge_answer(question, passages)

    draft += "\n\nProfit is not available: Online Retail II has no cost column."
    answer = _maybe_llm(question, draft, passages)
    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "used_analytics_api": used_analytics,
        "analytics": analytics_payload,
        "retrieval": "langchain_faiss_embeddings",
        "metric_basis": "gross_revenue_no_cogs",
    }

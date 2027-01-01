from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_summary_kpis():
    response = client.get("/api/summary")
    assert response.status_code == 200
    payload = response.json()
    assert payload["revenue"] > 0
    assert payload["orders"] > 0
    assert payload["units_sold"] > 0
    assert payload["average_order_value"] > 0
    assert payload["active_customers"] > 0
    assert "profit" in payload["note"].lower()


def test_watchlist_ranks_low_revenue():
    response = client.get("/api/products/watchlist", params={"limit": 5})
    assert response.status_code == 200
    items = response.json()["items"]
    revenues = [item["revenue"] for item in items]
    assert revenues == sorted(revenues)
    assert all(item["orders"] >= 5 for item in items)


def test_predict_uses_saved_model_metrics():
    response = client.get("/api/predict")
    assert response.status_code == 200
    payload = response.json()
    assert payload["split"] == "chronological"
    assert "mae" in payload["linear_regression"]
    assert "rmse" in payload["linear_regression"]
    assert "r2" in payload["linear_regression"]
    assert payload["monthly_holdout"]


def test_export_csv():
    response = client.get("/api/export/summary.csv")
    assert response.status_code == 200
    assert "gross_revenue" in response.text
    assert "watchlist" in response.text

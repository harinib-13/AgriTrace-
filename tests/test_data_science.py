import pytest
from backend.database import SessionLocal
from data_science.price_analysis import analyze_crop_prices
from data_science.demand_analysis import analyze_crop_demand
from data_science.shop_recommendation import recommend_shops_for_crop
from data_science.anomaly_detection import detect_supply_chain_anomalies
from data_science.analytics import compute_supply_chain_kpis
from backend.models import Shop

def test_price_analysis():
    res = analyze_crop_prices()
    assert "Tomato" in res
    assert "min_price" in res["Tomato"]
    assert "max_price" in res["Tomato"]
    assert "avg_price" in res["Tomato"]
    assert "trend" in res["Tomato"]

def test_demand_analysis():
    demand = analyze_crop_demand()
    assert len(demand) > 0
    categories = [d["classification"] for d in demand]
    assert any("Demand" in c for c in categories)

def test_shop_recommendations():
    db = SessionLocal()
    shops = db.query(Shop).all()
    recs = recommend_shops_for_crop(18.4682, 74.5824, shops, "Tomato", 30.0)
    assert len(recs) == len(shops)
    assert recs[0]["match_score"] >= recs[-1]["match_score"]
    db.close()

def test_anomaly_detection_and_kpis():
    db = SessionLocal()
    anomalies = detect_supply_chain_anomalies(db)
    assert isinstance(anomalies, list)

    kpis = compute_supply_chain_kpis(db)
    assert "delivery_success_rate_pct" in kpis
    assert "total_registered_volume_kg" in kpis
    db.close()

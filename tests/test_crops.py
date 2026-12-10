import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def get_farmer_token():
    res = client.post("/api/auth/login", json={
        "email": "farmer@agritrace.local",
        "password": "Farmer@123"
    })
    return res.json()["access_token"]

def test_crop_registration():
    token = get_farmer_token()
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch farm id
    farms_res = client.get("/api/farms", headers=headers)
    assert farms_res.status_code == 200
    farm_id = farms_res.json()[0]["id"]

    crop_payload = {
        "crop_name": "Carrot",
        "variety": "Nantes Sweet",
        "quantity": 50.0,
        "unit": "KG",
        "farm_id": farm_id,
        "harvest_date": datetime.now(timezone.utc).isoformat(),
        "latitude": 18.4682,
        "longitude": 74.5824
    }

    res = client.post("/api/crops", json=crop_payload, headers=headers)
    assert res.status_code == 201
    data = res.json()
    assert data["crop_id"].startswith("CROP-")
    assert data["original_quantity"] == 50.0
    assert data["remaining_quantity"] == 50.0
    assert data["status"] == "PENDING_SHOP"

def test_crops_list():
    res = client.get("/api/crops")
    assert res.status_code == 200
    data = res.json()
    assert len(data) >= 4
    # Ensure crops have proper crop_id format
    for c in data:
        assert c["crop_id"].startswith("CROP-")

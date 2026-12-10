import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def get_token(email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]

def test_partial_quantity_acceptance_and_validation():
    # 1. Register a test crop of 30 KG
    farmer_token = get_token("farmer@agritrace.local", "Farmer@123")
    headers_farmer = {"Authorization": f"Bearer {farmer_token}"}

    farms_res = client.get("/api/farms", headers=headers_farmer)
    farm_id = farms_res.json()[0]["id"]

    crop_res = client.post("/api/crops", json={
        "crop_name": "Tomato",
        "variety": "Cherry Organic",
        "quantity": 30.0,
        "unit": "KG",
        "farm_id": farm_id,
        "harvest_date": datetime.now(timezone.utc).isoformat(),
        "latitude": 18.4682,
        "longitude": 74.5824
    }, headers=headers_farmer)

    assert crop_res.status_code == 201
    crop_data = crop_res.json()
    crop_pk = crop_data["id"]

    # 2. Login as Shop A
    shopA_token = get_token("shopA@agritrace.local", "Shop@123")
    headers_shopA = {"Authorization": f"Bearer {shopA_token}"}

    reqs_res = client.get("/api/shop-requests", headers=headers_shopA)
    assert reqs_res.status_code == 200
    # Find allocation for our newly registered crop
    alloc_A = next(a for a in reqs_res.json() if a["crop_id_pk"] == crop_pk)

    # 3. Validation Check: Try accepting 35 KG (exceeds 30 KG!) -> Must Fail with 400
    fail_res = client.post(f"/api/shop-requests/{alloc_A['id']}/accept", json={"accepted_quantity": 35.0}, headers=headers_shopA)
    assert fail_res.status_code == 400
    assert "exceeds" in fail_res.json()["detail"].lower()

    # 4. Shop A accepts 15 KG (Partial acceptance 1)
    acc_A = client.post(f"/api/shop-requests/{alloc_A['id']}/accept", json={"accepted_quantity": 15.0}, headers=headers_shopA)
    assert acc_A.status_code == 200
    assert acc_A.json()["remaining_quantity"] == 15.0
    assert acc_A.json()["crop_status"] == "PARTIALLY_ACCEPTED"
    assert "transport_code" in acc_A.json()
    assert "qr_code_id" in acc_A.json()

    # 5. Shop B logs in and accepts 10 KG (Partial acceptance 2)
    shopB_token = get_token("shopB@agritrace.local", "Shop@123")
    headers_shopB = {"Authorization": f"Bearer {shopB_token}"}
    reqs_B = client.get("/api/shop-requests", headers=headers_shopB).json()
    alloc_B = next(a for a in reqs_B if a["crop_id_pk"] == crop_pk)

    acc_B = client.post(f"/api/shop-requests/{alloc_B['id']}/accept", json={"accepted_quantity": 10.0}, headers=headers_shopB)
    assert acc_B.status_code == 200
    assert acc_B.json()["remaining_quantity"] == 5.0
    assert acc_B.json()["crop_status"] == "PARTIALLY_ACCEPTED"

    # 6. Shop C logs in and accepts remaining 5 KG (Full acceptance)
    shopC_token = get_token("shopC@agritrace.local", "Shop@123")
    headers_shopC = {"Authorization": f"Bearer {shopC_token}"}
    reqs_C = client.get("/api/shop-requests", headers=headers_shopC).json()
    alloc_C = next(a for a in reqs_C if a["crop_id_pk"] == crop_pk)

    # Check that accepting 10 KG fails because remaining is only 5 KG
    fail_C = client.post(f"/api/shop-requests/{alloc_C['id']}/accept", json={"accepted_quantity": 10.0}, headers=headers_shopC)
    assert fail_C.status_code == 400

    # Accept exact 5 KG
    acc_C = client.post(f"/api/shop-requests/{alloc_C['id']}/accept", json={"accepted_quantity": 5.0}, headers=headers_shopC)
    assert acc_C.status_code == 200
    assert acc_C.json()["remaining_quantity"] == 0.0
    assert acc_C.json()["crop_status"] == "FULLY_ACCEPTED"

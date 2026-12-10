import pytest
from datetime import datetime, timezone
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def get_token(email, password):
    res = client.post("/api/auth/login", json={"email": email, "password": password})
    return res.json()["access_token"]

def test_first_rider_wins_and_delivery_inventory():
    # 1. Farmer registers a crop for this transport test
    farmer_token = get_token("farmer@agritrace.local", "Farmer@123")
    headers_farmer = {"Authorization": f"Bearer {farmer_token}"}

    farms_res = client.get("/api/farms", headers=headers_farmer)
    farm_id = farms_res.json()[0]["id"]

    crop_res = client.post("/api/crops", json={
        "crop_name": "Potato",
        "variety": "Kufri Chipsona",
        "quantity": 25.0,
        "unit": "KG",
        "farm_id": farm_id,
        "harvest_date": datetime.now(timezone.utc).isoformat(),
        "latitude": 18.4682,
        "longitude": 74.5824
    }, headers=headers_farmer)
    assert crop_res.status_code == 201
    crop_pk = crop_res.json()["id"]

    # 2. Shop A accepts 25 KG -> automatically creates Transport in status "REQUESTED"
    shopA_token = get_token("shopA@agritrace.local", "Shop@123")
    headers_shopA = {"Authorization": f"Bearer {shopA_token}"}

    reqs = client.get("/api/shop-requests", headers=headers_shopA).json()
    alloc = next(a for a in reqs if a["crop_id_pk"] == crop_pk)

    acc = client.post(f"/api/shop-requests/{alloc['id']}/accept", json={"accepted_quantity": 25.0}, headers=headers_shopA)
    assert acc.status_code == 200

    # 3. Fetch available transports
    rider1_token = get_token("rider@agritrace.local", "Rider@123")
    rider2_token = get_token("rider2@agritrace.local", "Rider@123")
    headers_r1 = {"Authorization": f"Bearer {rider1_token}"}
    headers_r2 = {"Authorization": f"Bearer {rider2_token}"}

    avail_res = client.get("/api/transport?available_only=true", headers=headers_r1)
    assert avail_res.status_code == 200
    available_list = avail_res.json()
    assert len(available_list) > 0

    target_transport = next(t for t in available_list if t["crop_id_pk"] == crop_pk)
    transport_id = target_transport["id"]
    shop_id = target_transport["shop_id"]

    # 4. FIRST RIDER WINS: Rider 1 accepts
    acc1_res = client.post(f"/api/transport/{transport_id}/accept", headers=headers_r1)
    assert acc1_res.status_code == 200
    assert acc1_res.json()["status"] == "ASSIGNED"

    # 5. Concurrency Protection: Rider 2 tries to accept the SAME transport -> MUST FAIL WITH 409
    acc2_res = client.post(f"/api/transport/{transport_id}/accept", headers=headers_r2)
    assert acc2_res.status_code == 409
    assert "already been claimed" in acc2_res.json()["detail"].lower()

    # 6. Rider 1 progresses through transport status lifecycle
    # Checkpoint: PICKED_UP
    up1 = client.post(f"/api/transport/{transport_id}/status", json={
        "status": "PICKED_UP",
        "location_name": "Farm Gate Weighbridge",
        "notes": "Loaded into refrigerated vehicle."
    }, headers=headers_r1)
    assert up1.status_code == 200
    assert up1.json()["new_status"] == "PICKED_UP"

    # Checkpoint: IN_TRANSIT
    up2 = client.post(f"/api/transport/{transport_id}/status", json={
        "status": "IN_TRANSIT",
        "location_name": "State Highway 10",
        "notes": "Optimal transit speed."
    }, headers=headers_r1)
    assert up2.status_code == 200

    # Checkpoint: NEAR_SHOP
    up3 = client.post(f"/api/transport/{transport_id}/status", json={
        "status": "NEAR_SHOP",
        "location_name": "City Ring Road",
        "notes": "Approaching destination shop."
    }, headers=headers_r1)
    assert up3.status_code == 200

    # Checkpoint: DELIVERED -> Triggers automatic inventory update!
    up4 = client.post(f"/api/transport/{transport_id}/status", json={
        "status": "DELIVERED",
        "location_name": "Shop Unloading Bay",
        "notes": "Delivery signed and transferred."
    }, headers=headers_r1)
    assert up4.status_code == 200
    assert up4.json()["inventory_updated"] is True

    # 7. Verify Shop Inventory now contains this produce
    inv_res = client.get(f"/api/inventory/shop/{shop_id}")
    assert inv_res.status_code == 200
    items = inv_res.json()
    assert any(i["crop_id_pk"] == crop_pk for i in items)

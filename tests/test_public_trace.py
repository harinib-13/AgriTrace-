import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_public_customer_experience():
    # 1. Customer opens Public Trace -> Sees ALL 6 Shops
    shops_res = client.get("/api/public/shops")
    assert shops_res.status_code == 200
    shops = shops_res.json()
    assert len(shops) == 6
    shop_codes = [s["shop_code"] for s in shops]
    for code in ["SHOP-001", "SHOP-002", "SHOP-003", "SHOP-004", "SHOP-005", "SHOP-006"]:
        assert code in shop_codes

    # 2. Customer selects Shop A (SHOP-001)
    shopA_res = client.get("/api/public/shops/SHOP-001/crops")
    assert shopA_res.status_code == 200
    shopA_data = shopA_res.json()
    crops = shopA_data["crops"]

    # Verify Tomato, Onion, Potato are available in Shop A
    crop_names = [c["crop_name"] for c in crops]
    assert "Tomato" in crop_names
    assert "Onion" in crop_names
    assert "Potato" in crop_names

    # 3. Verify distinct crop images
    tomato_crop = next(c for c in crops if c["crop_name"] == "Tomato")
    onion_crop = next(c for c in crops if c["crop_name"] == "Onion")
    potato_crop = next(c for c in crops if c["crop_name"] == "Potato")

    assert tomato_crop["crop_photo_url"] != onion_crop["crop_photo_url"]
    assert onion_crop["crop_photo_url"] != potato_crop["crop_photo_url"]

    # 4. Verify QR codes are unique
    assert tomato_crop["qr_code_id"] != onion_crop["qr_code_id"]
    assert onion_crop["qr_code_id"] != potato_crop["qr_code_id"]

    # 5. Check real QR image response
    qr_img_res = client.get(f"/api/qr/{tomato_crop['crop_id']}/SHOP-001/image")
    assert qr_img_res.status_code == 200
    assert qr_img_res.headers["content-type"] == "image/png"

    # 6. Check complete verified trace page data
    trace_res = client.get(f"/api/public/trace/{tomato_crop['crop_id']}/SHOP-001")
    assert trace_res.status_code == 200
    trace = trace_res.json()

    assert trace["product"]["crop_name"] == "Tomato"
    assert "farmer" in trace
    assert trace["farmer"]["farmer_name"] != ""
    assert "farm_origin" in trace
    assert trace["farm_origin"]["farm_name"] != ""
    assert "shop" in trace
    assert trace["shop"]["shop_code"] == "SHOP-001"
    assert "transport" in trace
    assert trace["transport"]["rider_name"] != ""
    assert "timeline" in trace
    assert len(trace["timeline"]) >= 5


def test_product_trace_includes_all_shops_and_uses_product_qr():
    product_id = "CROP-2026-0001"
    response = client.get(f"/api/trace/{product_id}")

    assert response.status_code == 200
    trace = response.json()
    assert trace["product"]["product_id"] == product_id
    assert trace["product"]["name"] == "Tomato"
    assert [shop["shop_code"] for shop in trace["shops"]] == [
        "SHOP-001",
        "SHOP-002",
        "SHOP-003"
    ]
    assert len(trace["transport"]) == 3
    assert trace["timeline"] == sorted(
        trace["timeline"],
        key=lambda event: event["timestamp"] or ""
    )
    assert trace["pricing"]["purchase_price_per_unit"] is None
    assert trace["pricing"]["selling_price_per_unit"] is None
    assert trace["pricing"]["predicted_price_per_unit"] is None
    assert "hashed_password" not in str(trace)
    assert "token" not in str(trace).lower()

    qr_response = client.get(f"/api/qr/{product_id}/SHOP-001")
    assert qr_response.status_code == 200
    assert qr_response.json()["trace_url"].endswith(f"/trace/{product_id}")

    deep_link = client.get(f"/trace/{product_id}", follow_redirects=False)
    assert deep_link.status_code == 307
    assert deep_link.headers["location"] == f"/trace.html?crop_id={product_id}"


def test_product_trace_is_dynamic_and_returns_not_found_for_unknown_product():
    onion = client.get("/api/trace/CROP-2026-0002")
    assert onion.status_code == 200
    assert onion.json()["product"]["name"] == "Onion"
    assert onion.json()["product"]["product_id"] == "CROP-2026-0002"

    missing = client.get("/api/trace/NOT-A-REAL-PRODUCT")
    assert missing.status_code == 404
    assert "not found" in missing.json()["detail"].lower()

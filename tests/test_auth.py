import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_admin_login():
    res = client.post("/api/auth/login", json={
        "email": "admin@agritrace.local",
        "password": "Admin@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert "access_token" in data
    assert data["user"]["role"] == "ADMIN"
    assert data["user"]["email"] == "admin@agritrace.local"

def test_farmer_login():
    res = client.post("/api/auth/login", json={
        "email": "farmer@agritrace.local",
        "password": "Farmer@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["role"] == "FARMER"

def test_rider_login():
    res = client.post("/api/auth/login", json={
        "email": "rider@agritrace.local",
        "password": "Rider@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["role"] == "RIDER"

def test_shop_login():
    res = client.post("/api/auth/login", json={
        "email": "shopA@agritrace.local",
        "password": "Shop@123"
    })
    assert res.status_code == 200
    data = res.json()
    assert data["user"]["role"] == "SHOP_MANAGER"

def test_invalid_login():
    res = client.post("/api/auth/login", json={
        "email": "admin@agritrace.local",
        "password": "WrongPassword!"
    })
    assert res.status_code == 401

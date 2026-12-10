import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.database import engine, Base
from backend.seed import seed_database
from backend.routers import (
    auth, farmers, farms, crops, shops, shop_requests,
    transport, inventory, qr, public, notifications, admin
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
STATIC_DIR = os.path.join(FRONTEND_DIR, "static")
UPLOADS_DIR = os.path.join(BASE_DIR, "uploads")
QR_DIR = os.path.join(BASE_DIR, "generated_qr")

os.makedirs(STATIC_DIR, exist_ok=True)
os.makedirs(UPLOADS_DIR, exist_ok=True)
os.makedirs(QR_DIR, exist_ok=True)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Ensure database tables are created and sample data is seeded
    Base.metadata.create_all(bind=engine)
    seed_database()
    yield

app = FastAPI(
    title="AgriTrace API",
    description="Enterprise Agricultural Supply-Chain Traceability Platform: Farm → Shop → Customer",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth.router)
app.include_router(farmers.router)
app.include_router(farms.router)
app.include_router(crops.router)
app.include_router(shops.router)
app.include_router(shop_requests.router)
app.include_router(transport.router)
app.include_router(inventory.router)
app.include_router(qr.router)
app.include_router(public.router)
app.include_router(public.product_trace_router)
app.include_router(notifications.router)
app.include_router(admin.router)

# Mount static asset folders
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
app.mount("/uploads", StaticFiles(directory=UPLOADS_DIR), name="uploads")
app.mount("/generated_qr", StaticFiles(directory=QR_DIR), name="generated_qr")

# Frontend HTML Page Routes
@app.get("/")
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

@app.get("/login")
@app.get("/login.html")
def serve_login():
    return FileResponse(os.path.join(FRONTEND_DIR, "login.html"))

@app.get("/admin")
@app.get("/admin.html")
def serve_admin():
    return FileResponse(os.path.join(FRONTEND_DIR, "admin.html"))

@app.get("/farmer")
@app.get("/farmer.html")
def serve_farmer():
    return FileResponse(os.path.join(FRONTEND_DIR, "farmer.html"))

@app.get("/shop")
@app.get("/shop.html")
def serve_shop():
    return FileResponse(os.path.join(FRONTEND_DIR, "shop.html"))

@app.get("/rider")
@app.get("/rider.html")
def serve_rider():
    return FileResponse(os.path.join(FRONTEND_DIR, "rider.html"))

@app.get("/public-trace")
@app.get("/public-trace.html")
def serve_public_trace():
    return FileResponse(os.path.join(FRONTEND_DIR, "public-trace.html"))

@app.get("/shop-crops")
@app.get("/shop-crops.html")
def serve_shop_crops():
    return FileResponse(os.path.join(FRONTEND_DIR, "shop-crops.html"))

@app.get("/crop")
@app.get("/crop.html")
def serve_crop():
    return FileResponse(os.path.join(FRONTEND_DIR, "crop.html"))

@app.get("/qr")
@app.get("/qr.html")
def serve_qr():
    return FileResponse(os.path.join(FRONTEND_DIR, "qr.html"))

@app.get("/trace")
@app.get("/trace.html")
def serve_trace():
    return FileResponse(os.path.join(FRONTEND_DIR, "trace.html"))

# Product QR deep-link: /trace/{crop_id}
# Serves trace.html directly — JS reads crop_id from the URL path.
# This is the URL embedded in every QR code so scanning opens the page immediately.
@app.get("/trace/{crop_id}")
def product_trace_page(crop_id: str):
    return FileResponse(os.path.join(FRONTEND_DIR, "trace.html"))

# Legacy allocation QR deep-link: /trace/{crop_id}/{shop_id}
@app.get("/trace/{crop_id}/{shop_id}")
def product_trace_page_shop(crop_id: str, shop_id: str):
    return FileResponse(os.path.join(FRONTEND_DIR, "trace.html"))

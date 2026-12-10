from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import (
    User, Farmer, Farm, Shop, Rider, Crop, CropAllocation, TransportRequest, Inventory, QRRecord, TraceEvent
)
from backend.security import require_roles
from data_science.price_analysis import analyze_crop_prices
from data_science.demand_analysis import analyze_crop_demand
from data_science.anomaly_detection import detect_supply_chain_anomalies
from data_science.analytics import compute_supply_chain_kpis

router = APIRouter(prefix="/api/admin", tags=["Admin Portal"])

@router.get("/stats")
def get_admin_stats(db: Session = Depends(get_db)):
    """Summary dashboard KPIs directly computed from SQLite database."""
    total_farmers = db.query(Farmer).count()
    total_farms = db.query(Farm).count()
    total_crops = db.query(Crop).count()
    pending_shop_requests = db.query(CropAllocation).filter(CropAllocation.status == "PENDING").count()
    accepted_crops = db.query(CropAllocation).filter(CropAllocation.status == "ACCEPTED").count()
    active_transport = db.query(TransportRequest).filter(
        TransportRequest.status.in_(["REQUESTED", "ASSIGNED", "PICKED_UP", "IN_TRANSIT", "NEAR_SHOP"])
    ).count()
    delivered_crops = db.query(TransportRequest).filter(TransportRequest.status == "DELIVERED").count()
    total_shops = db.query(Shop).count()
    total_riders = db.query(Rider).count()
    total_qr_records = db.query(QRRecord).count()

    return {
        "total_farmers": total_farmers,
        "total_farms": total_farms,
        "total_crops": total_crops,
        "pending_shop_requests": pending_shop_requests,
        "accepted_crops": accepted_crops,
        "active_transport": active_transport,
        "delivered_crops": delivered_crops,
        "total_shops": total_shops,
        "total_riders": total_riders,
        "total_qr_records": total_qr_records
    }

@router.get("/data-science/price-analysis")
def get_price_analysis(crop: str = None):
    return analyze_crop_prices(crop)

@router.get("/data-science/demand-analysis")
def get_demand_analysis():
    return analyze_crop_demand()

@router.get("/data-science/anomalies")
def get_anomalies(db: Session = Depends(get_db)):
    return detect_supply_chain_anomalies(db)

@router.get("/data-science/kpis")
def get_kpis(db: Session = Depends(get_db)):
    return compute_supply_chain_kpis(db)

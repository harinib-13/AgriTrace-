from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import Shop, Crop, CropAllocation, Inventory
from backend.schemas import ShopResponse, NearbyShopResponse, CropResponse
from backend.services.distance_service import haversine_distance

router = APIRouter(prefix="/api/shops", tags=["Shops"])

@router.get("", response_model=List[ShopResponse])
def get_all_shops(db: Session = Depends(get_db)):
    shops = db.query(Shop).all()
    results = []
    for s in shops:
        # Count available crops in inventory
        crop_count = db.query(Inventory).filter(Inventory.shop_id == s.id, Inventory.quantity > 0).count()
        results.append(ShopResponse(
            id=s.id,
            shop_code=s.shop_code,
            shop_name=s.shop_name,
            email=s.email,
            phone=s.phone,
            address=s.address,
            village_area=s.village_area,
            district=s.district,
            state=s.state,
            latitude=s.latitude,
            longitude=s.longitude,
            available_crops_count=crop_count
        ))
    return results

@router.get("/nearby", response_model=List[NearbyShopResponse])
def get_nearby_shops(
    latitude: float = Query(..., description="Latitude of origin"),
    longitude: float = Query(..., description="Longitude of origin"),
    db: Session = Depends(get_db)
):
    shops = db.query(Shop).all()
    results = []
    for s in shops:
        dist = haversine_distance(latitude, longitude, s.latitude, s.longitude)
        crop_count = db.query(Inventory).filter(Inventory.shop_id == s.id, Inventory.quantity > 0).count()
        results.append(NearbyShopResponse(
            id=s.id,
            shop_code=s.shop_code,
            shop_name=s.shop_name,
            email=s.email,
            phone=s.phone,
            address=s.address,
            village_area=s.village_area,
            district=s.district,
            state=s.state,
            latitude=s.latitude,
            longitude=s.longitude,
            distance_km=dist,
            available_crops_count=crop_count
        ))
    results.sort(key=lambda x: x.distance_km)
    return results

@router.get("/{shop_id_or_code}", response_model=ShopResponse)
def get_shop_by_id_or_code(shop_id_or_code: str, db: Session = Depends(get_db)):
    if shop_id_or_code.isdigit():
        shop = db.query(Shop).filter(Shop.id == int(shop_id_or_code)).first()
    else:
        shop = db.query(Shop).filter(Shop.shop_code == shop_id_or_code.upper()).first()

    if not shop:
        raise HTTPException(status_code=404, detail=f"Shop {shop_id_or_code} not found")

    crop_count = db.query(Inventory).filter(Inventory.shop_id == shop.id, Inventory.quantity > 0).count()
    return ShopResponse(
        id=shop.id,
        shop_code=shop.shop_code,
        shop_name=shop.shop_name,
        email=shop.email,
        phone=shop.phone,
        address=shop.address,
        village_area=shop.village_area,
        district=shop.district,
        state=shop.state,
        latitude=shop.latitude,
        longitude=shop.longitude,
        available_crops_count=crop_count
    )

@router.get("/{shop_id_or_code}/crops")
def get_shop_crops(shop_id_or_code: str, db: Session = Depends(get_db)):
    """Return all crops that have been accepted or delivered to this shop."""
    if shop_id_or_code.isdigit():
        shop = db.query(Shop).filter(Shop.id == int(shop_id_or_code)).first()
    else:
        shop = db.query(Shop).filter(Shop.shop_code == shop_id_or_code.upper()).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    allocations = db.query(CropAllocation).filter(
        CropAllocation.shop_id == shop.id,
        CropAllocation.status == "ACCEPTED"
    ).all()

    items = []
    for a in allocations:
        crop = a.crop
        items.append({
            "allocation_id": a.id,
            "crop_id_pk": crop.id,
            "crop_id": crop.crop_id,
            "crop_name": crop.crop_name,
            "variety": crop.variety,
            "accepted_quantity": a.accepted_quantity,
            "unit": crop.unit,
            "status": crop.status,
            "crop_photo_url": crop.crop_photo_url,
            "harvest_date": crop.harvest_date,
            "has_qr": a.qr_record is not None
        })
    return items

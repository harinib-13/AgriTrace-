from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Inventory, Shop, Crop, QRRecord
from backend.schemas import InventoryResponse

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])

@router.get("")
def get_all_inventory(shop_id: Optional[int] = None, db: Session = Depends(get_db)):
    query = db.query(Inventory)
    if shop_id:
        query = query.filter(Inventory.shop_id == shop_id)

    items = query.order_by(Inventory.delivered_date.desc()).all()
    results = []
    for item in items:
        crop = item.crop
        shop = item.shop
        qr_code_id = item.qr_record.qr_code_id if item.qr_record else None

        results.append({
            "id": item.id,
            "shop_id": item.shop_id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "crop_id_pk": item.crop_id,
            "crop_id": crop.crop_id,
            "crop_name": item.crop_name,
            "variety": item.variety,
            "quantity": item.quantity,
            "unit": item.unit,
            "delivered_date": item.delivered_date,
            "crop_photo_url": crop.crop_photo_url,
            "qr_code_id": qr_code_id
        })
    return results

@router.get("/shop/{shop_id_or_code}")
def get_shop_inventory(shop_id_or_code: str, db: Session = Depends(get_db)):
    if shop_id_or_code.isdigit():
        shop = db.query(Shop).filter(Shop.id == int(shop_id_or_code)).first()
    else:
        shop = db.query(Shop).filter(Shop.shop_code == shop_id_or_code.upper()).first()

    if not shop:
        raise HTTPException(status_code=404, detail="Shop not found")

    items = db.query(Inventory).filter(Inventory.shop_id == shop.id).order_by(Inventory.delivered_date.desc()).all()
    results = []
    for item in items:
        crop = item.crop
        results.append({
            "id": item.id,
            "shop_id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "crop_id_pk": item.crop_id,
            "crop_id": crop.crop_id,
            "crop_name": item.crop_name,
            "variety": item.variety,
            "quantity": item.quantity,
            "unit": item.unit,
            "delivered_date": item.delivered_date,
            "crop_photo_url": crop.crop_photo_url,
            "qr_code_id": item.qr_record.qr_code_id if item.qr_record else None
        })
    return results

import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import QRRecord, Crop, Shop
from backend.services.qr_service import generate_crop_shop_qr, get_product_trace_url

router = APIRouter(prefix="/api/qr", tags=["QR Codes"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
QR_DIR = os.path.join(BASE_DIR, "generated_qr")


def resolve_crop_and_shop(crop_id_str: str, shop_id_str: str, db: Session):
    crop = db.query(Crop).filter(
        (Crop.crop_id == crop_id_str) | (Crop.id == int(crop_id_str) if crop_id_str.isdigit() else False)
    ).first()

    shop = db.query(Shop).filter(
        (Shop.shop_code == shop_id_str.upper()) | (Shop.id == int(shop_id_str) if shop_id_str.isdigit() else False)
    ).first()

    if not crop:
        raise HTTPException(status_code=404, detail=f"Crop '{crop_id_str}' not found")
    if not shop:
        raise HTTPException(status_code=404, detail=f"Shop '{shop_id_str}' not found")

    return crop, shop


def _ensure_qr_current(crop, shop, db: Session) -> tuple:
    """
    Return (qr_rec, qr_filepath, qr_data) after verifying the QR image exists
    and encodes the current base URL.  Regenerates if the URL has drifted
    (e.g. the laptop IP changed between runs).
    """
    expected_trace_url = get_product_trace_url(crop.crop_id)
    filename = f"QR_{crop.crop_id}_{shop.shop_code}.png"
    filepath = os.path.join(QR_DIR, filename)

    qr_rec = db.query(QRRecord).filter(
        QRRecord.crop_id == crop.id,
        QRRecord.shop_id == shop.id
    ).first()

    # Determine whether we need to regenerate
    needs_regen = (
        not os.path.exists(filepath)
        or not qr_rec
        or qr_rec.trace_url != expected_trace_url
    )

    if needs_regen:
        qr_data = generate_crop_shop_qr(crop.crop_id, shop.shop_code)
        if qr_rec:
            qr_rec.trace_url = qr_data["trace_url"]
            qr_rec.qr_image_path = qr_data["relative_url"]
            db.commit()
        else:
            # Create a new QRRecord on the fly
            alloc = [a for a in crop.allocations if a.shop_id == shop.id]
            alloc_id = alloc[0].id if alloc else crop.id
            count = db.query(QRRecord).count() + 1
            qr_rec = QRRecord(
                qr_code_id=f"QR-{count:03d}",
                crop_id=crop.id,
                shop_id=shop.id,
                crop_allocation_id=alloc_id,
                trace_url=qr_data["trace_url"],
                qr_image_path=qr_data["relative_url"]
            )
            db.add(qr_rec)
            db.commit()
            db.refresh(qr_rec)
        return qr_rec, filepath, qr_data

    return qr_rec, filepath, {
        "trace_url": expected_trace_url,
        "relative_url": qr_rec.qr_image_path if qr_rec else f"/generated_qr/{filename}"
    }


@router.get("/{crop_id}/{shop_id}")
def get_qr_info(crop_id: str, shop_id: str, db: Session = Depends(get_db)):
    """Return QR metadata for a crop+shop pair, regenerating the QR image if the URL changed."""
    crop, shop = resolve_crop_and_shop(crop_id, shop_id, db)
    qr_rec, filepath, qr_data = _ensure_qr_current(crop, shop, db)

    return {
        "qr_code_id": qr_rec.qr_code_id,
        "crop_id": crop.crop_id,
        "crop_name": crop.crop_name,
        "variety": crop.variety,
        "shop_id": shop.shop_code,
        "shop_name": shop.shop_name,
        "trace_url": qr_data["trace_url"],
        "image_url": f"/api/qr/{crop.crop_id}/{shop.shop_code}/image",
        "download_url": f"/api/qr/{crop.crop_id}/{shop.shop_code}/download",
        "created_at": qr_rec.created_at
    }


@router.get("/{crop_id}/{shop_id}/image")
def get_qr_image(crop_id: str, shop_id: str, db: Session = Depends(get_db)):
    """Serve the QR code PNG image, regenerating if URL has changed since last run."""
    crop, shop = resolve_crop_and_shop(crop_id, shop_id, db)
    qr_rec, filepath, qr_data = _ensure_qr_current(crop, shop, db)
    return FileResponse(filepath, media_type="image/png")


@router.get("/{crop_id}/{shop_id}/download")
def download_qr_image(crop_id: str, shop_id: str, db: Session = Depends(get_db)):
    """Download the QR code PNG, regenerating if URL has changed since last run."""
    crop, shop = resolve_crop_and_shop(crop_id, shop_id, db)
    qr_rec, filepath, qr_data = _ensure_qr_current(crop, shop, db)
    return FileResponse(
        filepath,
        media_type="image/png",
        filename=f"AgriTrace_QR_{crop.crop_id}_{shop.shop_code}.png"
    )

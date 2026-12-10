import os
import shutil
from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import Crop, Farm, Farmer, Shop, CropAllocation, TraceEvent, Notification
from backend.schemas import CropCreate, CropResponse
from backend.security import get_current_user, require_roles
from backend.services.distance_service import haversine_distance
from backend.services.trace_service import add_trace_event, send_notification

router = APIRouter(prefix="/api/crops", tags=["Crops"])

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

FALLBACK_IMAGES = {
    "tomato": "/static/images/tomato.png",
    "onion": "/static/images/onion.png",
    "potato": "/static/images/potato.png",
    "carrot": "/static/images/carrot.png"
}

def get_default_crop_image(crop_name: str) -> str:
    key = crop_name.strip().lower()
    return FALLBACK_IMAGES.get(key, "/static/images/default-crop.png")

def generate_next_crop_id(db: Session) -> str:
    current_year = datetime.now().year
    year_prefix = f"CROP-{current_year}-"
    # Find max sequence for this year
    max_crop = db.query(Crop).filter(Crop.crop_id.like(f"{year_prefix}%")).order_by(Crop.id.desc()).first()
    if max_crop:
        try:
            seq_part = max_crop.crop_id.split("-")[-1]
            next_seq = int(seq_part) + 1
        except Exception:
            next_seq = db.query(Crop).count() + 1
    else:
        next_seq = 1
    return f"{year_prefix}{next_seq:04d}"

@router.get("", response_model=List[CropResponse])
def get_crops(
    farmer_id: Optional[int] = None,
    crop_name: Optional[str] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db)
):
    query = db.query(Crop)
    if farmer_id:
        query = query.filter(Crop.farmer_id == farmer_id)
    if crop_name:
        query = query.filter(Crop.crop_name.ilike(f"%{crop_name}%"))
    if status_filter:
        query = query.filter(Crop.status == status_filter)
    return query.order_by(Crop.id.desc()).all()

@router.get("/{crop_id_or_pk}", response_model=CropResponse)
def get_crop(crop_id_or_pk: str, db: Session = Depends(get_db)):
    if crop_id_or_pk.isdigit():
        crop = db.query(Crop).filter(Crop.id == int(crop_id_or_pk)).first()
    else:
        crop = db.query(Crop).filter(Crop.crop_id == crop_id_or_pk).first()

    if not crop:
        raise HTTPException(status_code=404, detail="Crop record not found")
    return crop

@router.post("/upload-photo")
async def upload_crop_photo(file: UploadFile = File(...)):
    """Upload crop photo with validation for JPG, PNG, WEBP and size."""
    allowed_exts = [".jpg", ".jpeg", ".png", ".webp"]
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed_exts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type {ext}. Supported formats: JPG, JPEG, PNG, WEBP."
        )

    # Read and validate max 5MB size
    contents = await file.read()
    if len(contents) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds maximum permitted limit of 5MB."
        )

    unique_filename = f"crop_{datetime.now().strftime('%Y%m%d%H%M%S')}_{os.path.basename(file.filename)}"
    dest_path = os.path.join(UPLOAD_DIR, unique_filename)
    with open(dest_path, "wb") as f:
        f.write(contents)

    return {"photo_url": f"/uploads/{unique_filename}"}

@router.post("", response_model=CropResponse, status_code=status.HTTP_201_CREATED)
def register_crop(
    payload: CropCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("ADMIN", "FARMER"))
):
    # Verify farm
    farm = db.query(Farm).filter(Farm.id == payload.farm_id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Selected Farm does not exist")

    farmer = farm.farmer
    if not farmer:
        raise HTTPException(status_code=404, detail="Farm has no associated farmer profile")

    # Generate sequential unique CROP-YYYY-####
    crop_id = generate_next_crop_id(db)

    # Image assignment
    photo_url = payload.crop_photo_url or get_default_crop_image(payload.crop_name)

    lat = payload.latitude if payload.latitude is not None else farm.latitude
    lon = payload.longitude if payload.longitude is not None else farm.longitude

    crop = Crop(
        crop_id=crop_id,
        crop_name=payload.crop_name.strip().title(),
        variety=payload.variety.strip(),
        original_quantity=payload.quantity,
        remaining_quantity=payload.quantity,
        unit=payload.unit.upper(),
        farm_id=farm.id,
        farmer_id=farmer.id,
        harvest_date=payload.harvest_date,
        crop_photo_url=photo_url,
        status="PENDING_SHOP",
        latitude=lat,
        longitude=lon
    )
    db.add(crop)
    db.flush()

    # 1. Add Trace Event: Registration
    add_trace_event(
        db=db,
        crop_id=crop.id,
        event_type="CROP_REGISTERED",
        title="Crop Registered on AgriTrace",
        description=f"Batch {crop_id} registered with initial harvest volume of {crop.original_quantity} {crop.unit}.",
        actor_name=farmer.user.full_name,
        actor_role="FARMER",
        location=f"{farm.farm_name}, {farm.village}, {farm.district}"
    )

    # 2. Add Trace Event: Harvested
    add_trace_event(
        db=db,
        crop_id=crop.id,
        event_type="HARVESTED",
        title="Produce Harvested & Quality Verified",
        description=f"Harvested {crop.variety} {crop.crop_name} from certified farm block.",
        actor_name=farmer.user.full_name,
        actor_role="FARMER",
        location=f"{farm.village}, {farm.district}",
        timestamp=crop.harvest_date
    )

    # 3. Find nearby shops and create shop requests
    all_shops = db.query(Shop).all()
    # Calculate distance for each shop
    shops_with_dist = []
    for s in all_shops:
        d = haversine_distance(lat, lon, s.latitude, s.longitude)
        shops_with_dist.append((s, d))

    # Sort shops by proximity
    shops_with_dist.sort(key=lambda x: x[1])

    # Broadcast requests to the nearest shops (or all 6 shops)
    for shop_obj, dist in shops_with_dist:
        alloc_count = db.query(CropAllocation).count() + 1
        alloc_code = f"REQ-{crop.crop_id}-{shop_obj.shop_code}"
        allocation = CropAllocation(
            allocation_code=alloc_code,
            crop_id=crop.id,
            shop_id=shop_obj.id,
            requested_quantity=crop.original_quantity,
            accepted_quantity=0.0,
            status="PENDING"
        )
        db.add(allocation)

        # Notify shop manager
        send_notification(
            db=db,
            user_id=shop_obj.user_id,
            title="New Crop Request Available",
            message=f"Farmer {farmer.user.full_name} has {crop.original_quantity} {crop.unit} of fresh {crop.crop_name} ({dist:.1f} km away).",
            type_="SHOP_REQUEST"
        )

    # Add Trace Event: Shop Request Sent
    nearest_summary = ", ".join([s.shop_name for s, _ in shops_with_dist[:3]])
    add_trace_event(
        db=db,
        crop_id=crop.id,
        event_type="SHOP_REQUEST_SENT",
        title="Dispatched Requests to Nearby Verified Shops",
        description=f"Automated broadcast to nearest retail outlets including {nearest_summary}.",
        actor_name="AgriTrace Smart Router",
        actor_role="SYSTEM",
        location=f"{farm.village}, {farm.district}"
    )

    db.commit()
    db.refresh(crop)
    return crop

from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Farm, Farmer
from backend.schemas import FarmResponse, FarmCreate
from backend.security import get_current_user, require_roles

router = APIRouter(prefix="/api/farms", tags=["Farms"])

@router.get("", response_model=List[FarmResponse])
def get_farms(farmer_id: int = None, db: Session = Depends(get_db)):
    query = db.query(Farm)
    if farmer_id:
        query = query.filter(Farm.farmer_id == farmer_id)
    return query.all()

@router.get("/{id}", response_model=FarmResponse)
def get_farm(id: int, db: Session = Depends(get_db)):
    farm = db.query(Farm).filter(Farm.id == id).first()
    if not farm:
        raise HTTPException(status_code=404, detail="Farm not found")
    return farm

@router.post("", response_model=FarmResponse, status_code=status.HTTP_201_CREATED)
def create_farm(
    payload: FarmCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("ADMIN", "FARMER"))
):
    target_farmer_id = payload.farmer_id
    if not target_farmer_id:
        # If logged in as farmer, use their farmer profile id
        if current_user.get("role") == "FARMER":
            target_farmer_id = current_user.get("profile_id")
        else:
            first_farmer = db.query(Farmer).first()
            if first_farmer:
                target_farmer_id = first_farmer.id
            else:
                raise HTTPException(status_code=400, detail="Farmer ID is required")

    farmer = db.query(Farmer).filter(Farmer.id == target_farmer_id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Associated farmer profile not found")

    count = db.query(Farm).count() + 1
    farm_code = f"FARM-{count:03d}"

    farm = Farm(
        farm_code=farm_code,
        farmer_id=target_farmer_id,
        farm_name=payload.farm_name,
        village=payload.village,
        district=payload.district,
        state=payload.state,
        latitude=payload.latitude,
        longitude=payload.longitude,
        farm_area_acres=payload.farm_area_acres,
        farm_image_url=payload.farm_image_url or "/static/images/farm1.png"
    )
    db.add(farm)
    db.commit()
    db.refresh(farm)
    return farm

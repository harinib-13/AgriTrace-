from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.database import get_db
from backend.models import Farmer, User
from backend.schemas import FarmerResponse, FarmerCreate
from backend.security import get_current_user, require_roles

router = APIRouter(prefix="/api/farmers", tags=["Farmers"])

@router.get("", response_model=List[FarmerResponse])
def get_farmers(db: Session = Depends(get_db)):
    farmers = db.query(Farmer).all()
    return farmers

@router.get("/{id}", response_model=FarmerResponse)
def get_farmer_by_id(id: int, db: Session = Depends(get_db)):
    farmer = db.query(Farmer).filter(Farmer.id == id).first()
    if not farmer:
        raise HTTPException(status_code=404, detail="Farmer not found")
    return farmer

@router.post("", response_model=FarmerResponse, status_code=status.HTTP_201_CREATED)
def create_farmer(
    payload: FarmerCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("ADMIN", "FARMER"))
):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User account not found")

    existing = db.query(Farmer).filter(Farmer.user_id == payload.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="Farmer profile already exists for this user")

    count = db.query(Farmer).count() + 1
    farmer_code = f"FARMER-{count:03d}"

    farmer = Farmer(
        farmer_code=farmer_code,
        user_id=payload.user_id,
        village=payload.village,
        district=payload.district,
        state=payload.state,
        latitude=payload.latitude,
        longitude=payload.longitude
    )
    db.add(farmer)
    db.commit()
    db.refresh(farmer)
    return farmer

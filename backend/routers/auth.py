from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import User, Farmer, Shop, Rider
from backend.schemas import LoginRequest, TokenResponse, UserResponse
from backend.security import verify_password, create_access_token, get_current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(func.lower(User.email) == email).first()

    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password. Please try again."
        )

    # Attach profile id if farmer, shop, or rider
    profile_id = None
    profile_code = None
    if user.role == "FARMER" and user.farmer_profile:
        profile_id = user.farmer_profile.id
        profile_code = user.farmer_profile.farmer_code
    elif user.role == "SHOP_MANAGER" and user.shop_profile:
        profile_id = user.shop_profile.id
        profile_code = user.shop_profile.shop_code
    elif user.role == "RIDER" and user.rider_profile:
        profile_id = user.rider_profile.id
        profile_code = user.rider_profile.rider_code

    token_data = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "full_name": user.full_name,
        "profile_id": profile_id,
        "profile_code": profile_code
    }
    token = create_access_token(token_data)

    return TokenResponse(
        access_token=token,
        token_type="bearer",
        user=UserResponse(
            id=user.id,
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            phone=user.phone,
            created_at=user.created_at
        )
    )

@router.get("/me")
def get_current_user_profile(
    current_user: dict = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    user_id = int(current_user["sub"])
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    extra = {}
    if user.role == "FARMER" and user.farmer_profile:
        extra = {
            "farmer_id": user.farmer_profile.id,
            "farmer_code": user.farmer_profile.farmer_code,
            "village": user.farmer_profile.village,
            "district": user.farmer_profile.district
        }
    elif user.role == "SHOP_MANAGER" and user.shop_profile:
        extra = {
            "shop_id": user.shop_profile.id,
            "shop_code": user.shop_profile.shop_code,
            "shop_name": user.shop_profile.shop_name,
            "address": user.shop_profile.address
        }
    elif user.role == "RIDER" and user.rider_profile:
        extra = {
            "rider_id": user.rider_profile.id,
            "rider_code": user.rider_profile.rider_code,
            "vehicle_number": user.rider_profile.vehicle_number
        }

    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "phone": user.phone,
        **extra
    }

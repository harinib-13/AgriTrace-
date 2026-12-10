from typing import Optional, List, Any
from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field

# ----------------- Auth -----------------
class LoginRequest(BaseModel):
    email: str
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    phone: Optional[str] = None
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# ----------------- Farms & Farmers -----------------
class FarmCreate(BaseModel):
    farmer_id: Optional[int] = None
    farm_name: str
    village: str
    district: str
    state: str
    latitude: float
    longitude: float
    farm_area_acres: float = 1.0
    farm_image_url: Optional[str] = None

class FarmResponse(BaseModel):
    id: int
    farm_code: str
    farmer_id: int
    farm_name: str
    village: str
    district: str
    state: str
    latitude: float
    longitude: float
    farm_area_acres: float
    farm_image_url: Optional[str] = None
    registration_date: datetime

    model_config = ConfigDict(from_attributes=True)

class FarmerCreate(BaseModel):
    user_id: int
    village: str
    district: str
    state: str
    latitude: float
    longitude: float

class FarmerResponse(BaseModel):
    id: int
    farmer_code: str
    user_id: int
    village: str
    district: str
    state: str
    latitude: float
    longitude: float
    user: Optional[UserResponse] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- Crops -----------------
class CropCreate(BaseModel):
    crop_name: str
    variety: str
    quantity: float = Field(gt=0, description="Quantity must be greater than zero")
    unit: str = "KG"
    farm_id: int
    harvest_date: datetime
    crop_photo_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None

class CropResponse(BaseModel):
    id: int
    crop_id: str
    crop_name: str
    variety: str
    original_quantity: float
    remaining_quantity: float
    unit: str
    farm_id: int
    farmer_id: int
    harvest_date: datetime
    crop_photo_url: Optional[str] = None
    status: str
    latitude: float
    longitude: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# ----------------- Shops -----------------
class ShopResponse(BaseModel):
    id: int
    shop_code: str
    shop_name: str
    email: str
    phone: str
    address: str
    village_area: str
    district: str
    state: str
    latitude: float
    longitude: float
    available_crops_count: Optional[int] = 0

    model_config = ConfigDict(from_attributes=True)

class NearbyShopResponse(ShopResponse):
    distance_km: float

# ----------------- Shop Requests / Allocations -----------------
class ShopAcceptRequest(BaseModel):
    accepted_quantity: float = Field(gt=0, description="Accepted quantity must be greater than zero")

class ShopRejectRequest(BaseModel):
    rejection_reason: Optional[str] = "Shop capacity exceeded or stock sufficient"

class CropAllocationResponse(BaseModel):
    id: int
    allocation_code: str
    crop_id: int
    shop_id: int
    requested_quantity: float
    accepted_quantity: float
    status: str
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    crop_info: Optional[CropResponse] = None
    shop_info: Optional[ShopResponse] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- Transport -----------------
class TransportUpdateResponse(BaseModel):
    id: int
    transport_id: int
    status: str
    timestamp: datetime
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: str
    rider_id: Optional[int] = None
    notes: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

class TransportRequestResponse(BaseModel):
    id: int
    transport_code: str
    crop_id: int
    crop_allocation_id: int
    shop_id: int
    quantity: float
    pickup_location: str
    destination_location: str
    status: str
    assigned_rider_id: Optional[int] = None
    vehicle_number: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    crop_name: Optional[str] = None
    crop_id_str: Optional[str] = None
    crop_photo_url: Optional[str] = None
    shop_name: Optional[str] = None
    updates: Optional[List[TransportUpdateResponse]] = []

    model_config = ConfigDict(from_attributes=True)

class TransportAcceptRequest(BaseModel):
    vehicle_number: Optional[str] = None

class TransportStatusUpdateRequest(BaseModel):
    status: str  # PICKED_UP, IN_TRANSIT, NEAR_SHOP, DELIVERED
    location_name: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    notes: Optional[str] = None

# ----------------- Inventory -----------------
class InventoryResponse(BaseModel):
    id: int
    shop_id: int
    crop_id: int
    crop_name: str
    variety: str
    quantity: float
    unit: str
    delivered_date: datetime
    crop_id_str: Optional[str] = None
    crop_photo_url: Optional[str] = None
    qr_code_id: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)

# ----------------- QR & Trace -----------------
class QRRecordResponse(BaseModel):
    id: int
    qr_code_id: str
    crop_id_str: str
    shop_id_str: str
    trace_url: str
    qr_image_url: str
    created_at: datetime

class TraceEventResponse(BaseModel):
    id: int
    crop_id: int
    shop_id: Optional[int] = None
    event_type: str
    title: str
    description: str
    actor_name: str
    actor_role: str
    location: str
    timestamp: datetime

    model_config = ConfigDict(from_attributes=True)

class FullTraceResponse(BaseModel):
    crop: dict
    farmer: dict
    farm: dict
    harvest: dict
    shop: dict
    transport: Optional[dict] = None
    timeline: List[TraceEventResponse]
    qr_code_url: Optional[str] = None

# ----------------- Notifications -----------------
class NotificationResponse(BaseModel):
    id: int
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

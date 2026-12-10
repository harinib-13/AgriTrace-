from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean, ForeignKey, Text, UniqueConstraint, Index
)
from sqlalchemy.orm import relationship
from backend.database import Base

def utcnow():
    return datetime.now(timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(120), nullable=False)
    role = Column(String(30), nullable=False, index=True)  # ADMIN, FARMER, SHOP_MANAGER, RIDER
    phone = Column(String(30), nullable=True)
    created_at = Column(DateTime, default=utcnow)

    # Relationships
    farmer_profile = relationship("Farmer", back_populates="user", uselist=False)
    shop_profile = relationship("Shop", back_populates="user", uselist=False)
    rider_profile = relationship("Rider", back_populates="user", uselist=False)
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(Integer, primary_key=True, index=True)
    farmer_code = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    village = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    user = relationship("User", back_populates="farmer_profile")
    farms = relationship("Farm", back_populates="farmer", cascade="all, delete-orphan")
    crops = relationship("Crop", back_populates="farmer")


class Farm(Base):
    __tablename__ = "farms"

    id = Column(Integer, primary_key=True, index=True)
    farm_code = Column(String(50), unique=True, index=True, nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="CASCADE"), nullable=False)
    farm_name = Column(String(150), nullable=False)
    village = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    farm_area_acres = Column(Float, default=1.0)
    farm_image_url = Column(String(255), nullable=True)
    registration_date = Column(DateTime, default=utcnow)

    farmer = relationship("Farmer", back_populates="farms")
    crops = relationship("Crop", back_populates="farm")


class Shop(Base):
    __tablename__ = "shops"

    id = Column(Integer, primary_key=True, index=True)
    shop_code = Column(String(50), unique=True, index=True, nullable=False)  # SHOP-001 ... SHOP-006
    shop_name = Column(String(150), nullable=False)  # Shop A ... Shop F
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    email = Column(String(120), nullable=False)
    phone = Column(String(30), nullable=False)
    address = Column(String(255), nullable=False)
    village_area = Column(String(100), nullable=False)
    district = Column(String(100), nullable=False)
    state = Column(String(100), nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="shop_profile")
    allocations = relationship("CropAllocation", back_populates="shop")
    transport_requests = relationship("TransportRequest", back_populates="shop")
    inventory_items = relationship("Inventory", back_populates="shop")
    qr_records = relationship("QRRecord", back_populates="shop")


class Rider(Base):
    __tablename__ = "riders"

    id = Column(Integer, primary_key=True, index=True)
    rider_code = Column(String(50), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    phone = Column(String(30), nullable=False)
    vehicle_type = Column(String(50), default="Truck / Pickup Van")
    vehicle_number = Column(String(50), nullable=False)
    is_available = Column(Boolean, default=True)
    current_latitude = Column(Float, nullable=True)
    current_longitude = Column(Float, nullable=True)

    user = relationship("User", back_populates="rider_profile")
    assigned_transports = relationship("TransportRequest", back_populates="rider")
    transport_updates = relationship("TransportUpdate", back_populates="rider")


class Crop(Base):
    __tablename__ = "crops"

    id = Column(Integer, primary_key=True, index=True)
    crop_id = Column(String(50), unique=True, index=True, nullable=False)  # CROP-YYYY-####
    crop_name = Column(String(100), nullable=False, index=True)
    variety = Column(String(100), nullable=False)
    original_quantity = Column(Float, nullable=False)
    remaining_quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="KG")
    farm_id = Column(Integer, ForeignKey("farms.id", ondelete="RESTRICT"), nullable=False)
    farmer_id = Column(Integer, ForeignKey("farmers.id", ondelete="RESTRICT"), nullable=False)
    harvest_date = Column(DateTime, nullable=False)
    crop_photo_url = Column(String(255), nullable=True)
    status = Column(String(50), default="REGISTERED", index=True)
    # REGISTERED, PENDING_SHOP, PARTIALLY_ACCEPTED, FULLY_ACCEPTED,
    # TRANSPORT_REQUESTED, RIDER_ASSIGNED, PICKED_UP, IN_TRANSIT, NEAR_SHOP, DELIVERED
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utcnow)

    farm = relationship("Farm", back_populates="crops")
    farmer = relationship("Farmer", back_populates="crops")
    allocations = relationship("CropAllocation", back_populates="crop", cascade="all, delete-orphan")
    transport_requests = relationship("TransportRequest", back_populates="crop")
    inventory_items = relationship("Inventory", back_populates="crop")
    qr_records = relationship("QRRecord", back_populates="crop")
    trace_events = relationship("TraceEvent", back_populates="crop", cascade="all, delete-orphan")


class CropAllocation(Base):
    __tablename__ = "crop_allocations"

    id = Column(Integer, primary_key=True, index=True)
    allocation_code = Column(String(50), unique=True, index=True, nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    shop_id = Column(Integer, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False)
    requested_quantity = Column(Float, nullable=False)
    accepted_quantity = Column(Float, default=0.0)
    status = Column(String(30), default="PENDING", index=True)  # PENDING, ACCEPTED, REJECTED
    rejection_reason = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    crop = relationship("Crop", back_populates="allocations")
    shop = relationship("Shop", back_populates="allocations")
    transport_request = relationship("TransportRequest", back_populates="allocation", uselist=False)
    qr_record = relationship("QRRecord", back_populates="allocation", uselist=False)

    __table_args__ = (
        UniqueConstraint("crop_id", "shop_id", name="uq_crop_shop_allocation"),
    )


class TransportRequest(Base):
    __tablename__ = "transport_requests"

    id = Column(Integer, primary_key=True, index=True)
    transport_code = Column(String(50), unique=True, index=True, nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    crop_allocation_id = Column(Integer, ForeignKey("crop_allocations.id", ondelete="CASCADE"), nullable=False, unique=True)
    shop_id = Column(Integer, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Float, nullable=False)
    pickup_location = Column(String(255), nullable=False)
    destination_location = Column(String(255), nullable=False)
    status = Column(String(50), default="REQUESTED", index=True)
    # REQUESTED, ASSIGNED, PICKED_UP, IN_TRANSIT, NEAR_SHOP, DELIVERED
    assigned_rider_id = Column(Integer, ForeignKey("riders.id", ondelete="SET NULL"), nullable=True, index=True)
    vehicle_number = Column(String(50), nullable=True)
    version = Column(Integer, default=1, nullable=False)  # For optimistic locking
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    crop = relationship("Crop", back_populates="transport_requests")
    allocation = relationship("CropAllocation", back_populates="transport_request")
    shop = relationship("Shop", back_populates="transport_requests")
    rider = relationship("Rider", back_populates="assigned_transports")
    updates = relationship("TransportUpdate", back_populates="transport", cascade="all, delete-orphan", order_by="TransportUpdate.timestamp.asc()")


class TransportUpdate(Base):
    __tablename__ = "transport_updates"

    id = Column(Integer, primary_key=True, index=True)
    transport_id = Column(Integer, ForeignKey("transport_requests.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(50), nullable=False)
    timestamp = Column(DateTime, default=utcnow)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    location_name = Column(String(255), nullable=False)
    rider_id = Column(Integer, ForeignKey("riders.id", ondelete="SET NULL"), nullable=True)
    notes = Column(Text, nullable=True)

    transport = relationship("TransportRequest", back_populates="updates")
    rider = relationship("Rider", back_populates="transport_updates")


class Inventory(Base):
    __tablename__ = "inventory"

    id = Column(Integer, primary_key=True, index=True)
    shop_id = Column(Integer, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False)
    crop_id = Column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    crop_name = Column(String(100), nullable=False)
    variety = Column(String(100), nullable=False)
    quantity = Column(Float, nullable=False)
    unit = Column(String(20), default="KG")
    delivered_date = Column(DateTime, default=utcnow)
    qr_record_id = Column(Integer, ForeignKey("qr_records.id", ondelete="SET NULL"), nullable=True)

    shop = relationship("Shop", back_populates="inventory_items")
    crop = relationship("Crop", back_populates="inventory_items")
    qr_record = relationship("QRRecord")

    __table_args__ = (
        UniqueConstraint("shop_id", "crop_id", name="uq_shop_crop_inventory"),
    )


class QRRecord(Base):
    __tablename__ = "qr_records"

    id = Column(Integer, primary_key=True, index=True)
    qr_code_id = Column(String(50), unique=True, index=True, nullable=False)  # e.g., QR-001
    crop_id = Column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False)
    shop_id = Column(Integer, ForeignKey("shops.id", ondelete="CASCADE"), nullable=False)
    crop_allocation_id = Column(Integer, ForeignKey("crop_allocations.id", ondelete="CASCADE"), nullable=False)
    trace_url = Column(String(255), nullable=False)
    qr_image_path = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=utcnow)

    crop = relationship("Crop", back_populates="qr_records")
    shop = relationship("Shop", back_populates="qr_records")
    allocation = relationship("CropAllocation", back_populates="qr_record")


class TraceEvent(Base):
    __tablename__ = "trace_events"

    id = Column(Integer, primary_key=True, index=True)
    crop_id = Column(Integer, ForeignKey("crops.id", ondelete="CASCADE"), nullable=False, index=True)
    shop_id = Column(Integer, ForeignKey("shops.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(50), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    actor_name = Column(String(120), nullable=False)
    actor_role = Column(String(50), nullable=False)
    location = Column(String(255), nullable=False)
    timestamp = Column(DateTime, default=utcnow, index=True)

    crop = relationship("Crop", back_populates="trace_events")


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(150), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="SYSTEM")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    user = relationship("User", back_populates="notifications")

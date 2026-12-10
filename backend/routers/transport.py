from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import (
    TransportRequest, TransportUpdate, Rider, Crop, Shop, Inventory,
    QRRecord, CropAllocation, User
)
from backend.schemas import (
    TransportRequestResponse, TransportAcceptRequest, TransportStatusUpdateRequest
)
from backend.security import get_current_user, require_roles
from backend.services.trace_service import add_trace_event, send_notification

router = APIRouter(prefix="/api/transport", tags=["Transport"])

@router.get("")
def get_transports(
    rider_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    available_only: Optional[bool] = False,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    query = db.query(TransportRequest)

    if available_only:
        query = query.filter(TransportRequest.status == "REQUESTED", TransportRequest.assigned_rider_id.is_(None))
    elif rider_id:
        query = query.filter(TransportRequest.assigned_rider_id == rider_id)
    elif current_user.get("role") == "RIDER" and not available_only:
        target_rider_id = current_user.get("profile_id")
        if target_rider_id:
            query = query.filter(TransportRequest.assigned_rider_id == target_rider_id)

    if status_filter:
        query = query.filter(TransportRequest.status == status_filter)

    transports = query.order_by(TransportRequest.id.desc()).all()
    results = []
    for tr in transports:
        crop = tr.crop
        shop = tr.shop
        rider_user = tr.rider.user if tr.rider else None
        farmer_user = crop.farmer.user

        results.append({
            "id": tr.id,
            "transport_code": tr.transport_code,
            "crop_id_pk": crop.id,
            "crop_id": crop.crop_id,
            "crop_name": crop.crop_name,
            "variety": crop.variety,
            "quantity": tr.quantity,
            "unit": crop.unit,
            "crop_photo_url": crop.crop_photo_url,
            "pickup_location": tr.pickup_location,
            "destination_location": tr.destination_location,
            "shop_id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "shop_phone": shop.phone,
            "farmer_name": farmer_user.full_name,
            "farmer_phone": farmer_user.phone or "N/A",
            "status": tr.status,
            "assigned_rider_id": tr.assigned_rider_id,
            "rider_name": rider_user.full_name if rider_user else None,
            "rider_phone": tr.rider.phone if tr.rider else None,
            "vehicle_number": tr.vehicle_number or (tr.rider.vehicle_number if tr.rider else None),
            "created_at": tr.created_at,
            "updated_at": tr.updated_at,
            "updates_count": len(tr.updates)
        })
    return results

@router.get("/{id}")
def get_transport_detail(id: int, db: Session = Depends(get_db)):
    tr = db.query(TransportRequest).filter(TransportRequest.id == id).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transport request not found")

    crop = tr.crop
    shop = tr.shop
    rider = tr.rider
    farmer_user = crop.farmer.user

    updates = [
        {
            "id": u.id,
            "status": u.status,
            "timestamp": u.timestamp,
            "location_name": u.location_name,
            "latitude": u.latitude,
            "longitude": u.longitude,
            "notes": u.notes,
            "rider_name": u.rider.user.full_name if u.rider and u.rider.user else "Transport Fleet"
        }
        for u in tr.updates
    ]

    return {
        "id": tr.id,
        "transport_code": tr.transport_code,
        "crop_id": crop.crop_id,
        "crop_name": crop.crop_name,
        "variety": crop.variety,
        "quantity": tr.quantity,
        "unit": crop.unit,
        "crop_photo_url": crop.crop_photo_url,
        "pickup_location": tr.pickup_location,
        "destination_location": tr.destination_location,
        "shop_id": shop.id,
        "shop_code": shop.shop_code,
        "shop_name": shop.shop_name,
        "shop_phone": shop.phone,
        "farmer_name": farmer_user.full_name,
        "farmer_phone": farmer_user.phone or "N/A",
        "status": tr.status,
        "assigned_rider_id": tr.assigned_rider_id,
        "rider_name": rider.user.full_name if rider else None,
        "rider_phone": rider.phone if rider else None,
        "vehicle_number": tr.vehicle_number,
        "updates": updates,
        "created_at": tr.created_at,
        "updated_at": tr.updated_at
    }

@router.post("/{id}/accept")
def accept_transport(
    id: int,
    payload: TransportAcceptRequest = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("RIDER", "ADMIN"))
):
    """
    FIRST RIDER WINS implementation with database-safe concurrency.
    Uses atomic conditional UPDATE to guarantee that only the first rider gets assigned.
    """
    # Identify rider
    rider_id = current_user.get("profile_id")
    if not rider_id and current_user.get("role") == "ADMIN":
        # Admin accepting on behalf of first available rider
        rider = db.query(Rider).first()
        rider_id = rider.id if rider else None

    if not rider_id:
        raise HTTPException(status_code=400, detail="Active rider profile required to accept transport.")

    rider = db.query(Rider).filter(Rider.id == rider_id).first()
    if not rider:
        raise HTTPException(status_code=404, detail="Rider profile not found")

    vehicle_num = (payload.vehicle_number if payload and payload.vehicle_number else None) or rider.vehicle_number

    # ATOMIC FIRST-RIDER-WINS QUERY
    now = datetime.now(timezone.utc)
    updated_rows = db.query(TransportRequest).filter(
        TransportRequest.id == id,
        TransportRequest.assigned_rider_id.is_(None),
        TransportRequest.status == "REQUESTED"
    ).update({
        TransportRequest.assigned_rider_id: rider.id,
        TransportRequest.vehicle_number: vehicle_num,
        TransportRequest.status: "ASSIGNED",
        TransportRequest.updated_at: now
    }, synchronize_session="fetch")

    if updated_rows == 0:
        # Check if already assigned to someone else
        existing = db.query(TransportRequest).filter(TransportRequest.id == id).first()
        if not existing:
            raise HTTPException(status_code=404, detail="Transport request not found")
        if existing.assigned_rider_id == rider.id:
            return {"success": True, "message": "You are already assigned to this transport request."}
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Transport request has already been claimed by another driver (First Rider Wins)."
        )

    tr = db.query(TransportRequest).filter(TransportRequest.id == id).first()
    crop = tr.crop
    crop.status = "RIDER_ASSIGNED"

    # Add Transport Update
    first_update = TransportUpdate(
        transport_id=tr.id,
        status="ASSIGNED",
        location_name=tr.pickup_location,
        rider_id=rider.id,
        notes=f"Driver {rider.user.full_name} ({vehicle_num}) assigned to pickup."
    )
    db.add(first_update)

    # Add Trace Event
    add_trace_event(
        db=db,
        crop_id=crop.id,
        shop_id=tr.shop_id,
        event_type="RIDER_ASSIGNED",
        title="Transport Driver Assigned",
        description=f"Driver {rider.user.full_name} accepted delivery dispatch (Vehicle {vehicle_num}).",
        actor_name=rider.user.full_name,
        actor_role="RIDER",
        location=tr.pickup_location
    )

    # Notifications
    send_notification(
        db=db,
        user_id=crop.farmer.user.id,
        title="Driver Assigned for Crop Pickup",
        message=f"{rider.user.full_name} is en route to collect {tr.quantity} {crop.unit} of {crop.crop_name}.",
        type_="TRANSPORT"
    )

    send_notification(
        db=db,
        user_id=tr.shop.user_id,
        title="Driver Dispatched for Order",
        message=f"Driver {rider.user.full_name} assigned to deliver {tr.quantity} {crop.unit} of {crop.crop_name}.",
        type_="TRANSPORT"
    )

    db.commit()

    return {
        "success": True,
        "message": f"Transport {tr.transport_code} successfully assigned to you.",
        "transport_id": tr.id,
        "status": "ASSIGNED",
        "rider_name": rider.user.full_name
    }

@router.post("/{id}/status")
def update_transport_status(
    id: int,
    payload: TransportStatusUpdateRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("RIDER", "ADMIN"))
):
    """
    Lifecycle updates: PICKED_UP -> IN_TRANSIT -> NEAR_SHOP -> DELIVERED.
    When DELIVERED, automatically adds accepted produce to Shop Inventory!
    """
    tr = db.query(TransportRequest).filter(TransportRequest.id == id).first()
    if not tr:
        raise HTTPException(status_code=404, detail="Transport request not found")

    new_status = payload.status.strip().upper()
    valid_statuses = ["PICKED_UP", "IN_TRANSIT", "NEAR_SHOP", "DELIVERED"]
    if new_status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid transport status. Must be one of: {', '.join(valid_statuses)}"
        )

    # Update transport record
    tr.status = new_status
    tr.updated_at = datetime.now(timezone.utc)

    rider_id = tr.assigned_rider_id or current_user.get("profile_id")
    rider = db.query(Rider).filter(Rider.id == rider_id).first() if rider_id else None
    rider_name = rider.user.full_name if rider and rider.user else "Assigned Courier"

    # 1. Log Transport Update
    update_log = TransportUpdate(
        transport_id=tr.id,
        status=new_status,
        timestamp=datetime.now(timezone.utc),
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_name=payload.location_name,
        rider_id=rider_id,
        notes=payload.notes or f"Checkpoint: {new_status.replace('_', ' ')}"
    )
    db.add(update_log)

    crop = tr.crop
    shop = tr.shop

    # Map to human-readable titles and descriptions
    status_mapping = {
        "PICKED_UP": ("Produce Collected at Farm", f"Driver {rider_name} loaded {tr.quantity} {crop.unit} of {crop.crop_name} from farm.", "PICKED_UP"),
        "IN_TRANSIT": ("In Transit to Retail Outlet", f"Consignment currently navigating highway corridor towards {shop.shop_name}.", "IN_TRANSIT"),
        "NEAR_SHOP": ("Approaching Destination Shop", f"Driver is within 2 km perimeter of {shop.shop_name}.", "NEAR_SHOP"),
        "DELIVERED": ("Delivered & Verified at Shop", f"Produce safely arrived and inspected at {shop.shop_name}. Added to active retail stock.", "DELIVERED")
    }

    event_title, event_desc, crop_status_equiv = status_mapping[new_status]
    crop.status = crop_status_equiv

    # 2. Add Trace Event
    add_trace_event(
        db=db,
        crop_id=crop.id,
        shop_id=shop.id,
        event_type=new_status,
        title=event_title,
        description=event_desc,
        actor_name=rider_name,
        actor_role="RIDER",
        location=payload.location_name
    )

    # 3. IF DELIVERED: AUTOMATICALLY UPDATE SHOP INVENTORY
    if new_status == "DELIVERED":
        # Find QR record for this allocation
        qr_rec = db.query(QRRecord).filter(
            QRRecord.crop_id == crop.id,
            QRRecord.shop_id == shop.id
        ).first()

        # Check existing inventory
        inv_item = db.query(Inventory).filter(
            Inventory.shop_id == shop.id,
            Inventory.crop_id == crop.id
        ).first()

        if inv_item:
            inv_item.quantity += tr.quantity
            inv_item.delivered_date = datetime.now(timezone.utc)
            if qr_rec:
                inv_item.qr_record_id = qr_rec.id
        else:
            inv_item = Inventory(
                shop_id=shop.id,
                crop_id=crop.id,
                crop_name=crop.crop_name,
                variety=crop.variety,
                quantity=tr.quantity,
                unit=crop.unit,
                delivered_date=datetime.now(timezone.utc),
                qr_record_id=qr_rec.id if qr_rec else None
            )
            db.add(inv_item)

        # Notify Shop
        send_notification(
            db=db,
            user_id=shop.user_id,
            title="Produce Delivered & Restocked",
            message=f"{tr.quantity} {crop.unit} of {crop.crop_name} delivered by {rider_name}. Ready for retail QR scanning.",
            type_="DELIVERY"
        )

        # Notify Farmer
        send_notification(
            db=db,
            user_id=crop.farmer.user.id,
            title="Consignment Successfully Delivered",
            message=f"Your {crop.crop_name} (Batch {crop.crop_id}) has reached {shop.shop_name} safely.",
            type_="DELIVERY"
        )

    db.commit()

    return {
        "success": True,
        "message": f"Transport status updated to {new_status}.",
        "new_status": new_status,
        "inventory_updated": new_status == "DELIVERED"
    }

from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import (
    Crop, CropAllocation, Shop, Farm, TransportRequest, QRRecord, User
)
from backend.schemas import ShopAcceptRequest, ShopRejectRequest, CropAllocationResponse
from backend.security import get_current_user, require_roles
from backend.services.qr_service import generate_crop_shop_qr
from backend.services.trace_service import add_trace_event, send_notification, broadcast_role_notification

router = APIRouter(prefix="/api/shop-requests", tags=["Shop Requests"])

@router.get("")
def get_shop_requests(
    shop_id: Optional[int] = None,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Retrieve crop requests for a shop manager or admin."""
    target_shop_id = shop_id
    if current_user.get("role") == "SHOP_MANAGER":
        target_shop_id = current_user.get("profile_id")

    query = db.query(CropAllocation)
    if target_shop_id:
        query = query.filter(CropAllocation.shop_id == target_shop_id)
    if status_filter:
        query = query.filter(CropAllocation.status == status_filter)

    allocations = query.order_by(CropAllocation.id.desc()).all()
    results = []
    for a in allocations:
        crop = a.crop
        shop = a.shop
        farm = crop.farm
        farmer_user = crop.farmer.user
        results.append({
            "id": a.id,
            "allocation_code": a.allocation_code,
            "crop_id_pk": crop.id,
            "crop_id": crop.crop_id,
            "crop_name": crop.crop_name,
            "variety": crop.variety,
            "original_quantity": crop.original_quantity,
            "remaining_quantity": crop.remaining_quantity,
            "requested_quantity": a.requested_quantity,
            "accepted_quantity": a.accepted_quantity,
            "unit": crop.unit,
            "status": a.status,
            "rejection_reason": a.rejection_reason,
            "crop_status": crop.status,
            "crop_photo_url": crop.crop_photo_url,
            "harvest_date": crop.harvest_date,
            "farmer_name": farmer_user.full_name,
            "farmer_phone": farmer_user.phone or "N/A",
            "farm_name": farm.farm_name,
            "location": f"{farm.village}, {farm.district}, {farm.state}",
            "shop_id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "created_at": a.created_at
        })
    return results

@router.post("/{allocation_id}/accept")
def accept_crop_request(
    allocation_id: int,
    payload: ShopAcceptRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("SHOP_MANAGER", "ADMIN"))
):
    """
    Partial or Full Quantity Acceptance.
    Strictly verifies that accepted_quantity <= remaining_quantity and <= original_quantity.
    Automatically spawns Transport Request and individual QR code.
    """
    # Lock/select allocation
    allocation = db.query(CropAllocation).filter(CropAllocation.id == allocation_id).first()
    if not allocation:
        raise HTTPException(status_code=404, detail="Crop request allocation not found")

    if allocation.status == "ACCEPTED":
        raise HTTPException(status_code=400, detail="This request has already been accepted.")

    # Verify ownership if shop manager
    if current_user.get("role") == "SHOP_MANAGER":
        if allocation.shop_id != current_user.get("profile_id"):
            raise HTTPException(status_code=403, detail="Unauthorized to accept requests for other shops.")

    crop = db.query(Crop).filter(Crop.id == allocation.crop_id).with_for_update().first()
    if not crop:
        raise HTTPException(status_code=404, detail="Associated crop record not found")

    qty = round(payload.accepted_quantity, 2)
    if qty <= 0:
        raise HTTPException(status_code=400, detail="Accepted quantity must be greater than zero.")

    # CRITICAL VALIDATION: Check remaining quantity
    current_remaining = round(crop.remaining_quantity, 2)
    if qty > current_remaining:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Accepted quantity ({qty} {crop.unit}) exceeds remaining available quantity ({current_remaining} {crop.unit})."
        )

    # Calculate total accepted across all shops for this crop
    current_total_accepted = db.query(func.sum(CropAllocation.accepted_quantity)).filter(
        CropAllocation.crop_id == crop.id,
        CropAllocation.status == "ACCEPTED"
    ).scalar() or 0.0

    if (current_total_accepted + qty) > crop.original_quantity + 1e-4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Total accepted allocations ({current_total_accepted + qty} {crop.unit}) would exceed original crop quantity ({crop.original_quantity} {crop.unit})."
        )

    # Update allocation
    allocation.accepted_quantity = qty
    allocation.status = "ACCEPTED"
    allocation.updated_at = datetime.now(timezone.utc)

    # Deduct remaining quantity
    crop.remaining_quantity = round(crop.remaining_quantity - qty, 2)
    if crop.remaining_quantity <= 0.001:
        crop.remaining_quantity = 0.0
        crop.status = "FULLY_ACCEPTED"
    else:
        crop.status = "PARTIALLY_ACCEPTED"

    shop = allocation.shop
    farm = crop.farm
    farmer_user = crop.farmer.user

    # Generate Unique QR for this Crop + Shop Allocation
    qr_data = generate_crop_shop_qr(crop.crop_id, shop.shop_code)
    qr_count = db.query(QRRecord).count() + 1
    qr_record = QRRecord(
        qr_code_id=f"QR-{qr_count:03d}",
        crop_id=crop.id,
        shop_id=shop.id,
        crop_allocation_id=allocation.id,
        trace_url=qr_data["trace_url"],
        qr_image_path=qr_data["relative_url"]
    )
    db.add(qr_record)
    db.flush()

    # Automatically create Transport Request
    tr_count = db.query(TransportRequest).count() + 1
    transport_code = f"TR-{datetime.now().year}-{tr_count:04d}"
    transport = TransportRequest(
        transport_code=transport_code,
        crop_id=crop.id,
        crop_allocation_id=allocation.id,
        shop_id=shop.id,
        quantity=qty,
        pickup_location=f"{farm.farm_name}, {farm.village}, {farm.district}",
        destination_location=f"{shop.shop_name}, {shop.address}, {shop.village_area}",
        status="REQUESTED"
    )
    db.add(transport)

    # Add Trace Events
    add_trace_event(
        db=db,
        crop_id=crop.id,
        shop_id=shop.id,
        event_type="SHOP_ACCEPTED",
        title=f"Shop Accepted {qty} {crop.unit}",
        description=f"{shop.shop_name} accepted order of {qty} {crop.unit}. Remaining on farm: {crop.remaining_quantity} {crop.unit}.",
        actor_name=shop.shop_name,
        actor_role="SHOP_MANAGER",
        location=f"{shop.shop_name}, {shop.district}"
    )

    add_trace_event(
        db=db,
        crop_id=crop.id,
        shop_id=shop.id,
        event_type="TRANSPORT_REQUESTED",
        title="Transport Pickup Requested",
        description=f"Generated Transport {transport_code} for {qty} {crop.unit} dispatched to regional rider pool.",
        actor_name="AgriTrace Logistics Engine",
        actor_role="SYSTEM",
        location=f"{farm.village}, {farm.district}"
    )

    # Notify Farmer
    send_notification(
        db=db,
        user_id=farmer_user.id,
        title="Crop Accepted by Shop",
        message=f"{shop.shop_name} accepted {qty} {crop.unit} of your {crop.crop_name} (Batch {crop.crop_id}). Transport scheduled.",
        type_="SHOP_ACCEPTANCE"
    )

    # Broadcast notification to all Riders
    broadcast_role_notification(
        db=db,
        role="RIDER",
        title="New Delivery Route Available",
        message=f"Pickup {qty} {crop.unit} of {crop.crop_name} from {farm.farm_name} to {shop.shop_name}.",
        type_="TRANSPORT_BROADCAST"
    )

    db.commit()
    db.refresh(allocation)

    return {
        "success": True,
        "message": f"Successfully accepted {qty} {crop.unit} for {shop.shop_name}.",
        "allocation_id": allocation.id,
        "accepted_quantity": allocation.accepted_quantity,
        "remaining_quantity": crop.remaining_quantity,
        "crop_status": crop.status,
        "transport_code": transport_code,
        "qr_code_id": qr_record.qr_code_id,
        "trace_url": qr_record.trace_url
    }

@router.post("/{allocation_id}/reject")
def reject_crop_request(
    allocation_id: int,
    payload: ShopRejectRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("SHOP_MANAGER", "ADMIN"))
):
    """Shop declines/rejects a crop request."""
    allocation = db.query(CropAllocation).filter(CropAllocation.id == allocation_id).first()
    if not allocation:
        raise HTTPException(status_code=404, detail="Crop request not found")

    allocation.status = "REJECTED"
    allocation.rejection_reason = payload.rejection_reason
    allocation.updated_at = datetime.now(timezone.utc)

    # Notify farmer
    crop = allocation.crop
    shop = allocation.shop
    send_notification(
        db=db,
        user_id=crop.farmer.user.id,
        title="Shop Request Update",
        message=f"{shop.shop_name} was unable to accept {crop.crop_name}: {payload.rejection_reason}",
        type_="SHOP_REJECTION"
    )

    db.commit()
    return {"success": True, "message": "Request marked as rejected."}

from typing import List, Optional
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from backend.database import get_db
from backend.models import (
    Shop, Crop, CropAllocation, Inventory, QRRecord, TraceEvent, Farm, Farmer, User,
    TransportRequest
)
from backend.services.qr_service import generate_crop_shop_qr

router = APIRouter(prefix="/api/public", tags=["Public Customer Experience"])
product_trace_router = APIRouter(prefix="/api", tags=["Public Product Traceability"])

@router.get("/shops")
def get_public_shops(db: Session = Depends(get_db)):
    """Public endpoint to list all retail shops with their active crop counts."""
    shops = db.query(Shop).order_by(Shop.shop_code.asc()).all()
    results = []
    for s in shops:
        crop_count = db.query(Inventory).filter(Inventory.shop_id == s.id, Inventory.quantity > 0).count()
        results.append({
            "id": s.id,
            "shop_code": s.shop_code,
            "shop_name": s.shop_name,
            "phone": s.phone,
            "address": s.address,
            "village_area": s.village_area,
            "district": s.district,
            "state": s.state,
            "latitude": s.latitude,
            "longitude": s.longitude,
            "available_crops_count": crop_count
        })
    return results

@router.get("/shops/{shop_id_or_code}/crops")
def get_public_shop_crops(shop_id_or_code: str, db: Session = Depends(get_db)):
    """Public endpoint returning all delivered/available crops in a specific shop."""
    if shop_id_or_code.isdigit():
        shop = db.query(Shop).filter(Shop.id == int(shop_id_or_code)).first()
    else:
        shop = db.query(Shop).filter(Shop.shop_code == shop_id_or_code.upper()).first()

    if not shop:
        raise HTTPException(status_code=404, detail=f"Shop '{shop_id_or_code}' not found")

    # Get delivered crops from inventory
    inventory_items = db.query(Inventory).filter(
        Inventory.shop_id == shop.id,
        Inventory.quantity > 0
    ).all()

    crops_list = []
    for item in inventory_items:
        crop = item.crop
        qr_rec = db.query(QRRecord).filter(
            QRRecord.crop_id == crop.id,
            QRRecord.shop_id == shop.id
        ).first()

        qr_code_id = qr_rec.qr_code_id if qr_rec else f"QR-{crop.crop_id}-{shop.shop_code}"

        crops_list.append({
            "crop_id": crop.crop_id,
            "crop_name": item.crop_name,
            "variety": item.variety,
            "quantity": item.quantity,
            "unit": item.unit,
            "status": crop.status,
            "crop_photo_url": crop.crop_photo_url,
            "harvest_date": crop.harvest_date,
            "delivered_date": item.delivered_date,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "qr_code_id": qr_code_id,
            "qr_image_url": f"/api/qr/{crop.crop_id}/{shop.shop_code}/image",
            "trace_page_url": f"/trace/{crop.crop_id}"
        })

    return {
        "shop": {
            "id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "address": shop.address,
            "village_area": shop.village_area,
            "district": shop.district,
            "state": shop.state,
            "phone": shop.phone,
            "latitude": shop.latitude,
            "longitude": shop.longitude
        },
        "crops": crops_list
    }

def _format_timestamp(value):
    return value.isoformat() if value else None


def _format_timeline_timestamp(value):
    return {
        "timestamp": _format_timestamp(value),
        "date": value.strftime("%d %b %Y") if value else "",
        "time": value.strftime("%I:%M %p") if value else ""
    }


def build_product_trace(product_id: str, db: Session):
    crop = db.query(Crop).filter(Crop.crop_id == product_id).first()
    if not crop:
        raise HTTPException(status_code=404, detail=f"Product '{product_id}' not found")

    farmer = crop.farmer
    farmer_user = farmer.user
    farm = crop.farm
    allocations = db.query(CropAllocation).filter(
        CropAllocation.crop_id == crop.id
    ).order_by(CropAllocation.created_at.asc(), CropAllocation.id.asc()).all()
    transports = db.query(TransportRequest).filter(
        TransportRequest.crop_id == crop.id
    ).order_by(TransportRequest.created_at.asc(), TransportRequest.id.asc()).all()
    transport_by_allocation = {
        transport.crop_allocation_id: transport for transport in transports
    }
    inventory_by_shop = {
        item.shop_id: item
        for item in db.query(Inventory).filter(Inventory.crop_id == crop.id).all()
    }
    shops_by_id = {allocation.shop_id: allocation.shop for allocation in allocations}

    shop_journeys = []
    transport_journeys = []
    timeline = []
    all_updates = []
    for allocation in allocations:
        shop = allocation.shop
        transport = transport_by_allocation.get(allocation.id)
        inventory = inventory_by_shop.get(shop.id)
        rider = transport.rider if transport else None
        updates = []
        if transport:
            for update in transport.updates:
                actor_name = (
                    update.rider.user.full_name
                    if update.rider and update.rider.user
                    else "Transport system"
                )
                updates.append({
                    "status": update.status,
                    **_format_timeline_timestamp(update.timestamp),
                    "location": update.location_name,
                    "notes": update.notes,
                    "actor_name": actor_name
                })
                all_updates.append((update, transport, shop))

            status_timestamps = {
                update.status: _format_timestamp(update.timestamp)
                for update in transport.updates
            }
            transport_journeys.append({
                "transport_code": transport.transport_code,
                "shop_code": shop.shop_code,
                "shop_name": shop.shop_name,
                "driver_name": rider.user.full_name if rider else None,
                "vehicle_type": rider.vehicle_type if rider else None,
                "vehicle_number": (
                    transport.vehicle_number or (rider.vehicle_number if rider else None)
                ),
                "pickup_location": transport.pickup_location,
                "destination_location": transport.destination_location,
                "status": transport.status,
                "assigned_at": status_timestamps.get("ASSIGNED"),
                "picked_up_at": status_timestamps.get("PICKED_UP"),
                "delivered_at": status_timestamps.get("DELIVERED"),
                "created_at": _format_timestamp(transport.created_at),
                "updated_at": _format_timestamp(transport.updated_at),
                "updates": updates
            })

        shop_journeys.append({
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "manager_name": shop.user.full_name if shop.user else None,
            "location": f"{shop.village_area}, {shop.district}, {shop.state}",
            "address": shop.address,
            "allocation_status": allocation.status,
            "status": (
                transport.status
                if transport
                else "AVAILABLE"
                if inventory and inventory.quantity > 0
                else allocation.status
            ),
            "requested_quantity": allocation.requested_quantity,
            "accepted_quantity": allocation.accepted_quantity,
            "unit": crop.unit,
            "requested_at": _format_timestamp(allocation.created_at),
            "accepted_at": (
                _format_timestamp(allocation.updated_at)
                if allocation.status == "ACCEPTED"
                else None
            ),
            "received_at": (
                _format_timestamp(inventory.delivered_date) if inventory else None
            ),
            "purchase_price_per_unit": None,
            "selling_price_per_unit": None
        })

    for event in db.query(TraceEvent).filter(
        TraceEvent.crop_id == crop.id
    ).order_by(TraceEvent.timestamp.asc(), TraceEvent.id.asc()).all():
        timeline.append({
            **_format_timeline_timestamp(event.timestamp),
            "_sort_timestamp": _format_timestamp(event.timestamp) or "",
            "_sort_id": event.id,
            "event_type": event.event_type,
            "title": event.title,
            "description": event.description,
            "location": event.location,
            "actor_name": event.actor_name,
            "actor_role": event.actor_role,
            "shop_code": (
                shops_by_id[event.shop_id].shop_code
                if event.shop_id in shops_by_id
                else None
            )
        })

    for update, transport, shop in all_updates:
        timeline.append({
            **_format_timeline_timestamp(update.timestamp),
            "_sort_timestamp": _format_timestamp(update.timestamp) or "",
            "_sort_id": update.id,
            "event_type": update.status,
            "title": update.status.replace("_", " ").title(),
            "description": update.notes or f"Transport status updated to {update.status}.",
            "location": update.location_name,
            "actor_name": (
                update.rider.user.full_name
                if update.rider and update.rider.user
                else "Transport system"
            ),
            "actor_role": "RIDER" if update.rider_id else "SYSTEM",
            "shop_code": shop.shop_code,
            "transport_code": transport.transport_code
        })

    timeline.sort(key=lambda event: (event["_sort_timestamp"], event["_sort_id"]))
    for event in timeline:
        event.pop("_sort_timestamp")
        event.pop("_sort_id")

    latest_update = max(
        (update for update, _, _ in all_updates),
        key=lambda update: _format_timestamp(update.timestamp) or "",
        default=None
    )
    latest_inventory = max(
        inventory_by_shop.values(),
        key=lambda item: _format_timestamp(item.delivered_date) or "",
        default=None
    )
    if latest_update:
        current_location = latest_update.location_name
    elif latest_inventory:
        current_location = latest_inventory.shop.address
    else:
        current_location = f"{farm.village}, {farm.district}, {farm.state}"

    qr_records = db.query(QRRecord).filter(
        QRRecord.crop_id == crop.id
    ).order_by(QRRecord.id.asc()).all()
    latest_transport = transports[-1] if transports else None

    return {
        "product": {
            "product_id": crop.crop_id,
            "crop_id": crop.crop_id,
            "name": crop.crop_name,
            "crop_name": crop.crop_name,
            "variety": crop.variety,
            "quantity": crop.original_quantity,
            "remaining_quantity": crop.remaining_quantity,
            "unit": crop.unit,
            "status": crop.status,
            "image_url": crop.crop_photo_url,
            "crop_photo_url": crop.crop_photo_url,
            "harvest_date": _format_timestamp(crop.harvest_date),
            "registered_at": _format_timestamp(crop.created_at),
            "current_location": current_location
        },
        "farmer": {
            "farmer_name": farmer_user.full_name,
            "farmer_code": farmer.farmer_code
        },
        "farm": {
            "farm_name": farm.farm_name,
            "farm_code": farm.farm_code,
            "village": farm.village,
            "district": farm.district,
            "state": farm.state,
            "latitude": farm.latitude,
            "longitude": farm.longitude,
            "coordinates_available": (
                farm.latitude is not None and farm.longitude is not None
            ),
            "geotag_verified": None,
            "farm_area_acres": farm.farm_area_acres,
            "farm_image_url": farm.farm_image_url
        },
        "shops": shop_journeys,
        "transport": transport_journeys,
        "timeline": timeline,
        "pricing": {
            "currency": "INR",
            "unit": crop.unit,
            "farmer_expected_price_per_unit": None,
            "purchase_price_per_unit": None,
            "selling_price_per_unit": None,
            "expected_total_selling_value": None,
            "predicted_price_per_unit": None,
            "prediction_basis": None
        },
        "verification": {
            "valid": True,
            "status": "VALID",
            "product_id": crop.crop_id,
            "qr_code_ids": [record.qr_code_id for record in qr_records],
            "qr_code_id": qr_records[0].qr_code_id if qr_records else None
        },
        "final_destination": (
            {
                "shop_code": latest_transport.shop.shop_code,
                "shop_name": latest_transport.shop.shop_name,
                "location": latest_transport.destination_location
            }
            if latest_transport
            else None
        ),
        "latest_transport_status": latest_transport.status if latest_transport else None
    }


@product_trace_router.get("/trace/{product_id}")
def get_product_trace(product_id: str, db: Session = Depends(get_db)):
    """Return all public traceability records for one registered product."""
    return build_product_trace(product_id, db)


@router.get("/trace/{crop_id_str}/{shop_id_str}")
def get_public_crop_trace(crop_id_str: str, shop_id_str: str, db: Session = Depends(get_db)):
    """
    Public verified transparency trace containing:
    - Product Details
    - Farmer Profile
    - Farm Geolocation
    - Harvest Details
    - Shop Destination
    - Transport & Rider Information
    - Immutable Audit Timeline
    """
    crop = db.query(Crop).filter(Crop.crop_id == crop_id_str).first()
    if not crop:
        raise HTTPException(status_code=404, detail=f"Crop with ID '{crop_id_str}' not found")

    shop = db.query(Shop).filter(
        (Shop.shop_code == shop_id_str.upper()) | (Shop.id == int(shop_id_str) if shop_id_str.isdigit() else False)
    ).first()
    if not shop:
        raise HTTPException(status_code=404, detail=f"Shop with ID '{shop_id_str}' not found")

    farmer = crop.farmer
    farmer_user = farmer.user
    farm = crop.farm

    # Find allocation for this crop + shop
    allocation = db.query(CropAllocation).filter(
        CropAllocation.crop_id == crop.id,
        CropAllocation.shop_id == shop.id
    ).first()

    accepted_qty = allocation.accepted_quantity if allocation else crop.original_quantity

    # Find transport request
    transport = db.query(TransportRequest).filter(
        TransportRequest.crop_id == crop.id,
        TransportRequest.shop_id == shop.id
    ).order_by(TransportRequest.id.desc()).first()

    rider_info = None
    if transport and transport.rider:
        rider = transport.rider
        rider_user = rider.user
        rider_info = {
            "rider_name": rider_user.full_name,
            "rider_phone": rider.phone,
            "vehicle_type": rider.vehicle_type,
            "vehicle_number": transport.vehicle_number or rider.vehicle_number,
            "pickup_location": transport.pickup_location,
            "destination_location": transport.destination_location,
            "transport_code": transport.transport_code,
            "transport_status": transport.status
        }

    # QR details
    qr_rec = db.query(QRRecord).filter(
        QRRecord.crop_id == crop.id,
        QRRecord.shop_id == shop.id
    ).first()
    if not qr_rec:
        qr_data = generate_crop_shop_qr(crop.crop_id, shop.shop_code)
        qr_image_url = qr_data["relative_url"]
        qr_code_id = f"QR-{crop.crop_id}-{shop.shop_code}"
    else:
        qr_image_url = f"/api/qr/{crop.crop_id}/{shop.shop_code}/image"
        qr_code_id = qr_rec.qr_code_id

    # Timeline events
    # We query all events for this crop, prioritizing events specific to this shop or global events
    events = db.query(TraceEvent).filter(
        TraceEvent.crop_id == crop.id,
        (TraceEvent.shop_id == shop.id) | (TraceEvent.shop_id.is_(None))
    ).order_by(TraceEvent.timestamp.asc()).all()

    timeline_items = [
        {
            "id": ev.id,
            "event_type": ev.event_type,
            "title": ev.title,
            "description": ev.description,
            "actor_name": ev.actor_name,
            "actor_role": ev.actor_role,
            "location": ev.location,
            "timestamp": ev.timestamp.strftime("%Y-%m-%d %H:%M:%S") if ev.timestamp else "",
            "date": ev.timestamp.strftime("%d %b %Y") if ev.timestamp else "",
            "time": ev.timestamp.strftime("%I:%M %p") if ev.timestamp else ""
        }
        for ev in events
    ]

    return {
        "product": {
            "crop_id": crop.crop_id,
            "crop_name": crop.crop_name,
            "variety": crop.variety,
            "quantity": accepted_qty,
            "unit": crop.unit,
            "status": crop.status,
            "crop_photo_url": crop.crop_photo_url,
            "qr_code_id": qr_code_id,
            "qr_image_url": qr_image_url
        },
        "farmer": {
            "farmer_name": farmer_user.full_name,
            "farmer_code": farmer.farmer_code,
            "phone": farmer_user.phone or "N/A"
        },
        "farm_origin": {
            "farm_name": farm.farm_name,
            "farm_code": farm.farm_code,
            "village": farm.village,
            "district": farm.district,
            "state": farm.state,
            "latitude": farm.latitude,
            "longitude": farm.longitude,
            "farm_area_acres": farm.farm_area_acres,
            "farm_image_url": farm.farm_image_url
        },
        "harvest": {
            "variety": crop.variety,
            "harvest_date": crop.harvest_date.strftime("%d %B %Y") if crop.harvest_date else "N/A",
            "original_quantity": crop.original_quantity,
            "unit": crop.unit,
            "harvested_by": farmer_user.full_name
        },
        "shop": {
            "shop_id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "address": shop.address,
            "location": f"{shop.village_area}, {shop.district}, {shop.state}",
            "phone": shop.phone,
            "accepted_quantity": accepted_qty,
            "latitude": shop.latitude,
            "longitude": shop.longitude
        },
        "transport": rider_info,
        "timeline": timeline_items
    }

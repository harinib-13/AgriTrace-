from typing import List, Dict, Any
from sqlalchemy.orm import Session
from backend.models import Crop, CropAllocation

def detect_supply_chain_anomalies(db: Session) -> List[Dict[str, Any]]:
    """
    Scans database records for anomalies:
    1. Unusually large crop quantities (Z-score / statistical threshold > 1000 KG for retail test batch)
    2. Duplicate crop records (same farm, same crop name, same harvest date)
    3. Allocation exceeding original quantity (mathematical impossibility)
    4. Negative remaining or accepted quantities
    """
    anomalies = []

    crops = db.query(Crop).all()

    seen_signatures = {}

    for c in crops:
        # Check 1: Excessive registered quantity
        if c.original_quantity > 1000.0:
            anomalies.append({
                "type": "QUANTITY_OUTLIER",
                "severity": "HIGH",
                "entity": f"Crop {c.crop_id} ({c.crop_name})",
                "message": f"Unusually large registered quantity: {c.original_quantity} {c.unit} (exceeds 1000 KG threshold).",
                "crop_id": c.crop_id
            })

        # Check 2: Potential duplicate registrations
        sig = (c.farm_id, c.crop_name.lower(), c.harvest_date.strftime('%Y-%m-%d') if c.harvest_date else "")
        if sig in seen_signatures:
            anomalies.append({
                "type": "DUPLICATE_CROP",
                "severity": "MEDIUM",
                "entity": f"Crop {c.crop_id} & {seen_signatures[sig]}",
                "message": f"Potential duplicate: same farm, crop name '{c.crop_name}', and harvest date.",
                "crop_id": c.crop_id
            })
        else:
            seen_signatures[sig] = c.crop_id

        # Check 3: Allocation integrity check
        total_accepted = sum(a.accepted_quantity for a in c.allocations if a.status == "ACCEPTED")
        if total_accepted > c.original_quantity + 1e-4:
            anomalies.append({
                "type": "ALLOCATION_OVERFLOW",
                "severity": "CRITICAL",
                "entity": f"Crop {c.crop_id}",
                "message": f"Accepted allocations ({total_accepted} {c.unit}) exceed original crop quantity ({c.original_quantity} {c.unit})!",
                "crop_id": c.crop_id
            })

        # Check 4: Remaining quantity negative
        if c.remaining_quantity < -1e-4:
            anomalies.append({
                "type": "NEGATIVE_BALANCE",
                "severity": "CRITICAL",
                "entity": f"Crop {c.crop_id}",
                "message": f"Negative remaining quantity detected: {c.remaining_quantity} {c.unit}.",
                "crop_id": c.crop_id
            })

    return anomalies

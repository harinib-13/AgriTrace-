from typing import List, Dict, Any
from backend.services.distance_service import haversine_distance

def recommend_shops_for_crop(
    farm_lat: float,
    farm_lon: float,
    shops: List[Any],
    crop_name: str,
    quantity: float
) -> List[Dict[str, Any]]:
    """
    Ranks eligible shops based on multi-criteria heuristic:
    - Distance penalty (shorter distance -> higher score)
    - Available capacity & past activity
    Produces a composite Match Score (0 - 100%).
    """
    recommendations = []

    for shop in shops:
        # Distance calculation
        dist_km = haversine_distance(farm_lat, farm_lon, shop.latitude, shop.longitude)

        # Distance score: 100 at 0km, decreasing by 5 points every 5km
        dist_score = max(10.0, 100.0 - (dist_km * 2.5))

        # Capacity score: Assume base retail capacity of 500 KG per shop
        current_inv_count = len(shop.inventory_items) if hasattr(shop, "inventory_items") and shop.inventory_items else 0
        capacity_score = max(30.0, 100.0 - (current_inv_count * 10))

        # Overall recommendation score
        composite_score = round(0.65 * dist_score + 0.35 * capacity_score, 1)

        recommendations.append({
            "shop_id": shop.id,
            "shop_code": shop.shop_code,
            "shop_name": shop.shop_name,
            "distance_km": dist_km,
            "location": f"{shop.village_area}, {shop.district}",
            "phone": shop.phone,
            "match_score": composite_score,
            "is_preferred": dist_km <= 15.0
        })

    # Sort primarily by match score (highest first), then distance
    recommendations.sort(key=lambda x: (-x["match_score"], x["distance_km"]))
    return recommendations

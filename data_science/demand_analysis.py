import os
import pandas as pd
import numpy as np
from typing import Dict, Any, List

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "market_prices_sample.csv")

def analyze_crop_demand() -> List[Dict[str, Any]]:
    """
    Analyzes historical arrival quantities and demand scores.
    Categorizes each crop into:
    - High demand (score >= 0.70)
    - Medium demand (0.45 <= score < 0.70)
    - Low demand (score < 0.45)
    """
    if not os.path.exists(DATA_PATH):
        return []

    df = pd.read_csv(DATA_PATH)
    results = []

    for crop in df['crop'].unique():
        cdf = df[df['crop'] == crop]
        avg_demand_score = float(cdf['demand_score'].mean())
        total_arrival = float(cdf['arrival_quantity_kg'].sum())
        recent_arrival = float(cdf.tail(10)['arrival_quantity_kg'].mean())

        if avg_demand_score >= 0.65:
            classification = "High Demand"
            badge_class = "demand-high"
            color = "#2e7d32"  # Deep green
            recommendation = "Strong buyer appetite. Farmers can schedule harvests promptly."
        elif avg_demand_score >= 0.45:
            classification = "Medium Demand"
            badge_class = "demand-med"
            color = "#f39c12"  # Amber
            recommendation = "Balanced demand. Stagger distribution across multiple local shops."
        else:
            classification = "Low Demand"
            badge_class = "demand-low"
            color = "#c0392b"  # Red
            recommendation = "Market surplus. Prioritize cold storage or diversified retail channels."

        results.append({
            "crop": crop,
            "demand_score": round(avg_demand_score, 2),
            "classification": classification,
            "badge_class": badge_class,
            "color": color,
            "total_arrival_volume_kg": round(total_arrival, 0),
            "recent_daily_avg_kg": round(recent_arrival, 1),
            "recommendation": recommendation
        })

    results.sort(key=lambda x: x["demand_score"], reverse=True)
    return results

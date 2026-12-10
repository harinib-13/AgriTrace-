import os
import pandas as pd
import numpy as np
from typing import Dict, Any, List

DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "market_prices_sample.csv")

def analyze_crop_prices(crop_name: str = None) -> Dict[str, Any]:
    """
    Performs price trend analysis across markets for crops:
    Returns min, max, avg, price trend (UP, DOWN, STABLE), and recent history points.
    """
    if not os.path.exists(DATA_PATH):
        return {"error": "Market dataset not available"}

    df = pd.read_csv(DATA_PATH)
    df['date'] = pd.to_datetime(df['date'])

    if crop_name:
        df = df[df['crop'].str.lower() == crop_name.lower()]

    if df.empty:
        return {"error": f"No data available for crop: {crop_name}"}

    results = {}
    crops = df['crop'].unique()

    for c in crops:
        crop_df = df[df['crop'] == c].sort_values(by='date')
        prices = crop_df['price_per_kg']

        min_price = round(float(prices.min()), 2)
        max_price = round(float(prices.max()), 2)
        avg_price = round(float(prices.mean()), 2)

        # Recent 14-day trend
        recent_14 = crop_df.tail(14)
        if len(recent_14) >= 7:
            first_half = recent_14.head(7)['price_per_kg'].mean()
            second_half = recent_14.tail(7)['price_per_kg'].mean()
            diff_pct = ((second_half - first_half) / (first_half + 1e-5)) * 100
            if diff_pct > 2.5:
                trend = "UP"
            elif diff_pct < -2.5:
                trend = "DOWN"
            else:
                trend = "STABLE"
        else:
            diff_pct = 0.0
            trend = "STABLE"

        # Group by date for line chart points
        daily_trend = crop_df.groupby('date')['price_per_kg'].mean().reset_index()
        recent_points = daily_trend.tail(15)
        points = [
            {"date": row['date'].strftime('%Y-%m-%d'), "avg_price": round(float(row['price_per_kg']), 2)}
            for _, row in recent_points.iterrows()
        ]

        # Market-wise comparison
        mkt_comp = crop_df.groupby('market')['price_per_kg'].agg(['mean', 'min', 'max']).reset_index()
        markets = [
            {
                "market": row['market'],
                "avg": round(float(row['mean']), 2),
                "min": round(float(row['min']), 2),
                "max": round(float(row['max']), 2)
            }
            for _, row in mkt_comp.iterrows()
        ]

        results[c] = {
            "crop": c,
            "min_price": min_price,
            "max_price": max_price,
            "avg_price": avg_price,
            "trend": trend,
            "trend_percentage": round(float(diff_pct), 1),
            "chart_points": points,
            "markets": markets
        }

    return results if not crop_name else results.get(crops[0], {})

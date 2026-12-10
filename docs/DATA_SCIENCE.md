# AgriTrace Data Science & Predictive Analytics

The `data_science/` package contains active analytical modules operating on agricultural data:

## 1. `cleaning.py`
- Cleans multi-mandi arrival datasets, eliminates negative pricing, interpolates missing values, and standardizes crop nomenclature.

## 2. `feature_engineering.py`
- Constructs 7-day and 14-day rolling moving averages (`price_7d_ma`).
- Computes price volatility standard deviations and price momentum percentages.

## 3. `price_analysis.py`
- Aggregates min, max, and average prices across wholesale markets.
- Identifies 14-day trends (UP, DOWN, STABLE).

## 4. `demand_analysis.py`
- Categorizes crop demand into High Demand, Medium Demand, and Low Demand based on arrival volume and demand elasticity scores.

## 5. `shop_recommendation.py`
- Computes composite match scores based on Haversine distance and shop retail capacity to recommend optimal shops for harvest offloading.

## 6. `anomaly_detection.py`
- Scans database records for unusual batch volumes (>1000 KG), potential duplicate crop registrations, negative balances, and allocation overflows.

## 7. `analytics.py`
- Computes system KPIs: turnaround time, delivery success rate, food loss mitigation percentage, and retail volume distribution.

import pandas as pd
import numpy as np

def engineer_supply_chain_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Computes rolling averages, volatility, price momentum, and demand indicators.
    """
    df = df.copy()
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df.sort_values(by=['crop', 'date'], inplace=True)

    if 'price_per_kg' in df.columns and 'crop' in df.columns:
        # 7-day rolling moving average of price per crop
        df['price_7d_ma'] = df.groupby('crop')['price_per_kg'].transform(
            lambda s: s.rolling(window=7, min_periods=1).mean()
        )
        # Price volatility (std dev)
        df['price_volatility_7d'] = df.groupby('crop')['price_per_kg'].transform(
            lambda s: s.rolling(window=7, min_periods=1).std().fillna(0)
        )
        # Price momentum (percentage change)
        df['price_momentum'] = df.groupby('crop')['price_per_kg'].transform(
            lambda s: s.pct_change().fillna(0) * 100
        )

    if 'arrival_quantity_kg' in df.columns and 'crop' in df.columns:
        df['quantity_7d_ma'] = df.groupby('crop')['arrival_quantity_kg'].transform(
            lambda s: s.rolling(window=7, min_periods=1).mean()
        )

    return df

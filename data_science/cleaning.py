import pandas as pd
import numpy as np

def clean_agricultural_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans market and shipment records:
    - Drops duplicates
    - Fills or interpolates missing numeric values
    - Standardizes date strings to datetime
    - Caps extreme negative or unrealistic values
    """
    df = df.copy()
    df.drop_duplicates(inplace=True)

    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        df.dropna(subset=['date'], inplace=True)
        df.sort_values(by='date', inplace=True)

    numeric_cols = df.select_dtypes(include=[np.number]).columns
    for col in numeric_cols:
        # Cap impossible negative values
        df[col] = df[col].apply(lambda x: max(0.0, x) if pd.notnull(x) else x)
        # Fill missing with median
        if df[col].isnull().sum() > 0:
            df[col] = df[col].fillna(df[col].median())

    if 'crop' in df.columns:
        df['crop'] = df['crop'].astype(str).str.strip().str.capitalize()

    return df

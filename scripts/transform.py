import os
import pandas as pd
import numpy as np

TROY_OZ_TO_GRAM = 31.1035
CHI_IN_GRAMS = 3.75


def transform_market_data(raw_csv_path: str) -> str:
    df = pd.read_csv(raw_csv_path)
    df["Date"] = pd.to_datetime(df["Date"]).dt.date
    df = df.dropna(subset=["Close"]).sort_values(["symbol", "Date"])

    # Data quality assertion
    if (df["Close"] <= 0).any():
        raise ValueError("Data quality check failed: Found non-positive close prices.")

    # Calculate Gold-to-Silver Ratio by date
    pivoted = df.pivot(index="Date", columns="symbol", values="Close")
    if "GC=F" in pivoted.columns and "SI=F" in pivoted.columns:
        pivoted["gold_silver_ratio"] = pivoted["GC=F"] / pivoted["SI=F"]
        ratio_map = pivoted["gold_silver_ratio"].to_dict()
    else:
        ratio_map = {}

    enriched_frames = []
    for symbol, group in df.groupby("symbol"):
        g = group.copy().sort_values("Date")
        g["sma_7"] = g["Close"].rolling(window=7, min_periods=1).mean()
        g["sma_30"] = g["Close"].rolling(window=30, min_periods=1).mean()
        g["daily_return_pct"] = g["Close"].pct_change() * 100

        # Flag statistical anomalies (|z-score| > 2 over 30-day rolling window)
        rolling_std = g["daily_return_pct"].rolling(window=30, min_periods=5).std()
        rolling_mean = g["daily_return_pct"].rolling(window=30, min_periods=5).mean()
        z_score = (g["daily_return_pct"] - rolling_mean) / rolling_std.replace(0, np.nan)
        g["is_anomaly"] = z_score.abs().fillna(0) > 2.0

        # Convert Gold troy oz price to Gram & Cambodian Chi
        if symbol == "GC=F":
            g["price_per_gram_usd"] = g["Close"] / TROY_OZ_TO_GRAM
            g["price_per_chi_usd"] = g["price_per_gram_usd"] * CHI_IN_GRAMS
            g["gold_silver_ratio"] = g["Date"].map(ratio_map)
        else:
            g["price_per_gram_usd"] = None
            g["price_per_chi_usd"] = None
            g["gold_silver_ratio"] = None

        enriched_frames.append(g)

    result = pd.concat(enriched_frames, ignore_index=True)
    clean_path = raw_csv_path.replace("raw_market_", "clean_market_")
    result.to_csv(clean_path, index=False)
    print(f"Transformed {len(result)} rows -> {clean_path}")
    return clean_path
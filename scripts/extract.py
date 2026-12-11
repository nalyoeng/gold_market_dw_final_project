import os
from datetime import datetime
import pandas as pd
import yfinance as yf

RAW_DIR = "/opt/airflow/data/raw"
TICKERS = ["GC=F", "SI=F", "DX-Y.NYB"]


def extract_market_data(period: str = "1y") -> str:
    os.makedirs(RAW_DIR, exist_ok=True)
    frames = []

    for symbol in TICKERS:
        df = yf.download(symbol, period=period, interval="1d", progress=False)
        if df.empty:
            continue

        # Flatten MultiIndex columns if returned by newer yfinance versions
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df = df.reset_index()
        df["symbol"] = symbol
        frames.append(df)

    if not frames:
        raise ValueError("Extraction failed: No data returned from yfinance.")

    combined = pd.concat(frames, ignore_index=True)
    run_stamp = datetime.utcnow().strftime("%Y%m%d")
    output_path = os.path.join(RAW_DIR, f"raw_market_{run_stamp}.csv")
    combined.to_csv(output_path, index=False)
    print(f"Saved {len(combined)} raw rows to {output_path}")
    return output_path
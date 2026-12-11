import os
import pandas as pd
from sqlalchemy import create_engine, text

DW_CONN_STR = os.getenv(
    "DW_CONN_STR",
    "postgresql+psycopg2://dw_user:dw_password@postgres_dw:5432/gold_dw",
)


def load_to_warehouse(clean_csv_path: str) -> None:
    df = pd.read_csv(clean_csv_path)
    df["Date"] = pd.to_datetime(df["Date"])
    engine = create_engine(DW_CONN_STR)

    with engine.begin() as conn:
        # 1. Fetch asset_id mapping
        asset_rows = conn.execute(text("SELECT asset_id, symbol FROM dim_asset")).fetchall()
        asset_map = {row[1]: row[0] for row in asset_rows}

        # 2. Upsert dim_date
        unique_dates = df["Date"].drop_duplicates()
        for dt in unique_dates:
            conn.execute(
                text("""
                    INSERT INTO dim_date (date_id, year, quarter, month, day_of_week, is_weekend)
                    VALUES (:date_id, :year, :quarter, :month, :dow, :is_weekend)
                    ON CONFLICT (date_id) DO NOTHING
                """),
                {
                    "date_id": dt.date(),
                    "year": dt.year,
                    "quarter": (dt.month - 1) // 3 + 1,
                    "month": dt.month,
                    "dow": dt.strftime("%A"),
                    "is_weekend": dt.weekday() >= 5,
                },
            )

        # 3. Upsert fact_market_prices
        for _, row in df.iterrows():
            asset_id = asset_map.get(row["symbol"])
            if not asset_id:
                continue

            conn.execute(
                text("""
                    INSERT INTO fact_market_prices (
                        date_id, asset_id, open_price, high_price, low_price, close_price,
                        volume, price_per_gram_usd, price_per_chi_usd, sma_7, sma_30,
                        daily_return_pct, gold_silver_ratio, is_anomaly, updated_at
                    )
                    VALUES (
                        :date_id, :asset_id, :open_p, :high_p, :low_p, :close_p,
                        :volume, :gram_usd, :chi_usd, :sma_7, :sma_30,
                        :ret_pct, :gs_ratio, :is_anomaly, CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (date_id, asset_id) DO UPDATE SET
                        open_price = EXCLUDED.open_price,
                        high_price = EXCLUDED.high_price,
                        low_price = EXCLUDED.low_price,
                        close_price = EXCLUDED.close_price,
                        volume = EXCLUDED.volume,
                        price_per_gram_usd = EXCLUDED.price_per_gram_usd,
                        price_per_chi_usd = EXCLUDED.price_per_chi_usd,
                        sma_7 = EXCLUDED.sma_7,
                        sma_30 = EXCLUDED.sma_30,
                        daily_return_pct = EXCLUDED.daily_return_pct,
                        gold_silver_ratio = EXCLUDED.gold_silver_ratio,
                        is_anomaly = EXCLUDED.is_anomaly,
                        updated_at = CURRENT_TIMESTAMP
                """),
                {
                    "date_id": row["Date"].date(),
                    "asset_id": asset_id,
                    "open_p": None if pd.isna(row["Open"]) else float(row["Open"]),
                    "high_p": None if pd.isna(row["High"]) else float(row["High"]),
                    "low_p": None if pd.isna(row["Low"]) else float(row["Low"]),
                    "close_p": float(row["Close"]),
                    "volume": 0 if pd.isna(row["Volume"]) else int(row["Volume"]),
                    "gram_usd": None if pd.isna(row["price_per_gram_usd"]) else float(row["price_per_gram_usd"]),
                    "chi_usd": None if pd.isna(row["price_per_chi_usd"]) else float(row["price_per_chi_usd"]),
                    "sma_7": None if pd.isna(row["sma_7"]) else float(row["sma_7"]),
                    "sma_30": None if pd.isna(row["sma_30"]) else float(row["sma_30"]),
                    "ret_pct": None if pd.isna(row["daily_return_pct"]) else float(row["daily_return_pct"]),
                    "gs_ratio": None if pd.isna(row["gold_silver_ratio"]) else float(row["gold_silver_ratio"]),
                    "is_anomaly": bool(row["is_anomaly"]),
                },
            )
    print("Warehouse load complete.")
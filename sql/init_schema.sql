-- Dimension: Assets
CREATE TABLE IF NOT EXISTS dim_asset (
    asset_id SERIAL PRIMARY KEY,
    symbol VARCHAR(20) UNIQUE NOT NULL,
    asset_name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL
);

INSERT INTO dim_asset (symbol, asset_name, category) VALUES
    ('GC=F', 'Gold Futures', 'Precious Metal'),
    ('SI=F', 'Silver Futures', 'Precious Metal'),
    ('DX-Y.NYB', 'US Dollar Index', 'Currency Index')
ON CONFLICT (symbol) DO NOTHING;

-- Dimension: Dates
CREATE TABLE IF NOT EXISTS dim_date (
    date_id DATE PRIMARY KEY,
    year INT NOT NULL,
    quarter INT NOT NULL,
    month INT NOT NULL,
    day_of_week VARCHAR(15) NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

-- Fact: Daily Market Metrics
CREATE TABLE IF NOT EXISTS fact_market_prices (
    date_id DATE REFERENCES dim_date(date_id),
    asset_id INT REFERENCES dim_asset(asset_id),
    open_price NUMERIC(12, 4),
    high_price NUMERIC(12, 4),
    low_price NUMERIC(12, 4),
    close_price NUMERIC(12, 4) NOT NULL,
    volume BIGINT,
    price_per_gram_usd NUMERIC(12, 4),
    price_per_chi_usd NUMERIC(12, 4),
    sma_7 NUMERIC(12, 4),
    sma_30 NUMERIC(12, 4),
    daily_return_pct NUMERIC(8, 4),
    gold_silver_ratio NUMERIC(8, 4),
    is_anomaly BOOLEAN DEFAULT FALSE,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (date_id, asset_id)
);
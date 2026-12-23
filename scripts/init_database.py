
import os
import json
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text, MetaData, Table
from sqlalchemy.dialects.postgresql import insert

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

engine = create_engine(
    os.environ["DATABASE_URL"],
    pool_pre_ping=True
)

DATA = ROOT / "data"
REPORTS = ROOT / "reports"


# =====================================
# 1. CREATE DATABASE TABLES
# =====================================

schema = [

    """
    CREATE TABLE IF NOT EXISTS market_prices (
        id BIGSERIAL PRIMARY KEY,
        coin_id TEXT NOT NULL,
        symbol TEXT NOT NULL,
        date TIMESTAMPTZ NOT NULL,
        price_usd DOUBLE PRECISION,
        market_cap DOUBLE PRECISION,
        volume DOUBLE PRECISION,
        UNIQUE (coin_id, date)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS pool_ohlcv (
        id BIGSERIAL PRIMARY KEY,
        pool_address TEXT NOT NULL,
        network TEXT,
        pair TEXT,
        date TIMESTAMPTZ NOT NULL,
        open DOUBLE PRECISION,
        high DOUBLE PRECISION,
        low DOUBLE PRECISION,
        close DOUBLE PRECISION,
        volume DOUBLE PRECISION,
        UNIQUE (pool_address, date)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS chain_metrics (
        id BIGSERIAL PRIMARY KEY,
        origin_key TEXT NOT NULL,
        metric_key TEXT NOT NULL,
        date TIMESTAMPTZ NOT NULL,
        value DOUBLE PRECISION,
        UNIQUE (origin_key, metric_key, date)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS predictions (
        id BIGSERIAL PRIMARY KEY,
        pool TEXT NOT NULL,
        prediction_date DATE NOT NULL,
        last_observation DATE,
        current_close DOUBLE PRECISION,
        predicted_close DOUBLE PRECISION,
        baseline_close DOUBLE PRECISION,
        reference_forecast DOUBLE PRECISION,
        predicted_change_percent DOUBLE PRECISION,
        selected_method TEXT,
        trend TEXT,
        risk_level TEXT,
        signal TEXT,
        is_anomaly BOOLEAN,
        UNIQUE (pool, prediction_date)
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS anomalies (
        id BIGSERIAL PRIMARY KEY,
        date TIMESTAMPTZ NOT NULL UNIQUE,
        close DOUBLE PRECISION,
        return_1d DOUBLE PRECISION,
        volume_change DOUBLE PRECISION,
        anomaly_score DOUBLE PRECISION,
        is_anomaly INTEGER
    )
    """,

    """
    CREATE TABLE IF NOT EXISTS alerts (
        id BIGSERIAL PRIMARY KEY,
        created_at TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
        alert_type TEXT NOT NULL,
        message TEXT NOT NULL,
        status TEXT DEFAULT 'new'
    )
    """
]

with engine.begin() as conn:

    for query in schema:
        conn.execute(text(query))

print("Database tables created!")


# =====================================
# 2. INSERT OR UPDATE DATA
# =====================================

def save_data(df, table_name, keys):

    table = Table(
        table_name,
        MetaData(),
        autoload_with=engine
    )

    columns = [
        col.name
        for col in table.columns
        if col.name != "id"
        and col.name in df.columns
    ]

    clean = df[columns].copy()

    clean = clean.drop_duplicates(
        subset=keys,
        keep="last"
    )

    clean = clean.astype(object).where(
        pd.notna(clean), None
    )

    records = clean.to_dict("records")

    if not records:
        print(f"{table_name}: No data")
        return

    statement = insert(table)

    updates = {
        col: statement.excluded[col]
        for col in columns
        if col not in keys
    }

    statement = statement.on_conflict_do_update(
        index_elements=keys,
        set_=updates
    )

    with engine.begin() as conn:

        batch_size = 1000

        for start in range(0, len(records), batch_size):

            batch = records[start:start + batch_size]

            conn.execute(statement, batch)

    print(f"{table_name}: {len(records)} rows processed")


# =====================================
# 3. LOAD LOCAL DATASETS
# =====================================

print("\nLoading local datasets...")

market = pd.read_csv(
    DATA / "processed" / "coingecko_clean.csv"
)

pool = pd.read_csv(
    DATA / "raw" / "uniswap" / "weth_usdc_daily.csv"
)

growth = pd.read_csv(
    DATA / "processed" / "growthepie_clean.csv"
)

anomalies = pd.read_csv(
    DATA / "processed" / "anomaly_results.csv"
)

for df in [market, pool, growth, anomalies]:

    df["date"] = pd.to_datetime(
        df["date"],
        utc=True
    )


# =====================================
# 4. SAVE COINGECKO DATA
# =====================================

print("\nSaving CoinGecko data...")

save_data(
    market,
    "market_prices",
    ["coin_id", "date"]
)


# =====================================
# 5. SAVE UNISWAP DATA
# =====================================

print("\nSaving Uniswap data...")

save_data(
    pool,
    "pool_ohlcv",
    ["pool_address", "date"]
)


# =====================================
# 6. SAVE GROWTHEPIE DATA
# =====================================

print("\nSaving growthepie data...")

save_data(
    growth,
    "chain_metrics",
    ["origin_key", "metric_key", "date"]
)


# =====================================
# 7. SAVE ANOMALY RESULTS
# =====================================

print("\nSaving anomaly results...")

save_data(
    anomalies,
    "anomalies",
    ["date"]
)


# =====================================
# 8. SAVE DAILY PREDICTION
# =====================================

print("\nSaving daily prediction...")

with open(
    REPORTS / "latest_prediction.json",
    encoding="utf-8"
) as f:

    prediction = json.load(f)

prediction_df = pd.DataFrame([prediction])

for col in ["prediction_date", "last_observation"]:

    prediction_df[col] = pd.to_datetime(
        prediction_df[col]
    ).dt.date

save_data(
    prediction_df,
    "predictions",
    ["pool", "prediction_date"]
)


# =====================================
# 9. DATABASE SUMMARY
# =====================================

print("\n=== DATABASE SUMMARY ===")

tables = [
    "market_prices",
    "pool_ohlcv",
    "chain_metrics",
    "anomalies",
    "predictions",
    "alerts"
]

total = 0

with engine.connect() as conn:

    for table in tables:

        count = conn.execute(
            text(f"SELECT COUNT(*) FROM {table}")
        ).scalar()

        total += count

        print(f"{table}: {count} rows")

print("\nTotal rows:", total)

print("\nDATABASE INITIALIZATION COMPLETED!")

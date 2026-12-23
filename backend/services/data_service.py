
import json
import pandas as pd

from pathlib import Path
from fastapi import HTTPException
from sqlalchemy import text

from backend.database.connection import engine

ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = ROOT / "data" / "processed"
REPORT_DIR = ROOT / "reports"


def query_database(query, params=None):

    with engine.connect() as connection:

        result = connection.execute(
            text(query),
            params or {}
        )

        return [
            dict(row)
            for row in result.mappings().all()
        ]


def read_json(filename):

    path = REPORT_DIR / filename

    if not path.exists():

        raise HTTPException(
            status_code=404,
            detail=f"File not found: {filename}"
        )

    with open(path, encoding="utf-8") as file:
        return json.load(file)


def read_csv(filename, directory=DATA_DIR):

    path = directory / filename

    if not path.exists():

        raise HTTPException(
            status_code=404,
            detail=f"File not found: {filename}"
        )

    return pd.read_csv(path)


def dataframe_records(df):

    return json.loads(
        df.to_json(
            orient="records",
            date_format="iso"
        )
    )


def get_market_overview():

    query = """
        WITH ranked AS (
            SELECT *,
                ROW_NUMBER() OVER (
                    PARTITION BY coin_id
                    ORDER BY date DESC
                ) AS row_num
            FROM market_prices
        )

        SELECT
            coin_id,
            symbol,
            date,
            price_usd,
            market_cap,
            volume
        FROM ranked
        WHERE row_num = 1
        ORDER BY market_cap DESC NULLS LAST
    """

    return query_database(query)


def get_market_history(symbol, days):

    query = """
        SELECT
            date,
            symbol,
            price_usd,
            market_cap,
            volume
        FROM market_prices
        WHERE symbol = :symbol
        ORDER BY date DESC
        LIMIT :days
    """

    rows = query_database(
        query,
        {
            "symbol": symbol.upper(),
            "days": days
        }
    )

    return list(reversed(rows))


def get_pool_history(days):

    query = """
        SELECT
            date,
            pair,
            open,
            high,
            low,
            close,
            volume
        FROM pool_ohlcv
        ORDER BY date DESC
        LIMIT :days
    """

    rows = query_database(
        query,
        {"days": days}
    )

    return list(reversed(rows))


def get_pool_indicators(days):

    df = read_csv("uniswap_features.csv")

    columns = [
        "date",
        "close",
        "return_1d",
        "return_7d",
        "sma_7",
        "sma_14",
        "ema_12",
        "ema_26",
        "rsi_14",
        "macd",
        "macd_signal",
        "volatility_7d",
        "volume_change",
        "price_range"
    ]

    df = df.sort_values("date").tail(days)

    return dataframe_records(df[columns])


def get_anomalies(only_anomalies):

    query = """
        SELECT
            date,
            close,
            return_1d,
            volume_change,
            anomaly_score,
            is_anomaly
        FROM anomalies
    """

    if only_anomalies:
        query += " WHERE is_anomaly = 1"

    query += " ORDER BY date"

    return query_database(query)


def get_onchain_data(chain, metric):

    query = """
        SELECT
            date,
            origin_key,
            metric_key,
            value
        FROM chain_metrics
        WHERE origin_key = :chain
          AND metric_key = :metric
        ORDER BY date
    """

    return query_database(
        query,
        {
            "chain": chain.lower(),
            "metric": metric
        }
    )

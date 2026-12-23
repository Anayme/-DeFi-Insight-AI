
from datetime import datetime, timezone
from backend.routers.alert_rules import router as alert_rules_router
from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import text

from backend.database.connection import engine

from backend.services.data_service import (
    query_database,
    read_json,
    read_csv,
    dataframe_records,
    get_market_overview,
    get_market_history,
    get_pool_history,
    get_pool_indicators,
    get_anomalies,
    get_onchain_data,
    REPORT_DIR,
    ROOT
)

from backend.services.refresh_service import (
    start_refresh,
    get_status
)


app = FastAPI(
    title="DeFi Insight AI",
    description=(
        "Intelligent DeFi market analysis API. "
        "Market data, Uniswap pools, blockchain metrics, "
        "machine learning predictions and anomaly detection."
    ),
    version="1.0.0"
)

app.include_router(alert_rules_router)


TOKENS = [
    "ETH", "UNI", "AAVE",
    "LINK", "CRV", "COMP"
]

CHAINS = [
    "ethereum",
    "arbitrum",
    "optimism",
    "base"
]


# =====================================
# HOME AND HEALTH
# =====================================

@app.get("/", tags=["System"])
def home():

    return {
        "application": "DeFi Insight AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
        "sources": [
            "CoinGecko",
            "Uniswap V3",
            "growthepie"
        ]
    }


@app.get("/health", tags=["System"])
def health():

    try:

        with engine.connect() as connection:

            connection.execute(
                text("SELECT 1")
            )

        database_status = "connected"

    except Exception:

        database_status = "unavailable"

    model_dir = ROOT / "ml" / "saved_models"

    prediction_ready = (
        model_dir / "prediction_model.joblib"
    ).exists()

    anomaly_ready = (
        model_dir / "anomaly_model.joblib"
    ).exists()

    healthy = (
        database_status == "connected"
        and prediction_ready
        and anomaly_ready
    )

    return {
        "status": "healthy" if healthy else "degraded",
        "database": database_status,
        "prediction_model": prediction_ready,
        "anomaly_model": anomaly_ready,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()
    }


# =====================================
# MARKET DATA
# =====================================

@app.get("/market", tags=["Market"])
def market_overview():

    return get_market_overview()


@app.get("/market/history", tags=["Market"])
def market_history(
    symbol: str = "ETH",
    days: int = Query(90, ge=1, le=1000)
):

    symbol = symbol.upper()

    if symbol not in TOKENS:

        raise HTTPException(
            status_code=400,
            detail="Unsupported token"
        )

    return get_market_history(symbol, days)


# =====================================
# UNISWAP POOL
# =====================================

@app.get("/pool/ohlcv", tags=["Uniswap"])
def pool_ohlcv(
    days: int = Query(180, ge=1, le=1000)
):

    return get_pool_history(days)


@app.get("/pool/indicators", tags=["Uniswap"])
def pool_indicators(
    days: int = Query(90, ge=1, le=1000)
):

    return get_pool_indicators(days)


# =====================================
# MACHINE LEARNING PREDICTION
# =====================================

@app.get("/prediction/latest", tags=["Prediction"])
def latest_prediction():

    return read_json("latest_prediction.json")


@app.get("/prediction/history", tags=["Prediction"])
def prediction_history():

    return query_database(
        """
        SELECT *
        FROM predictions
        ORDER BY prediction_date DESC
        """
    )


@app.get("/prediction/metrics", tags=["Prediction"])
def prediction_metrics():

    return read_json("prediction_metrics.json")


@app.get("/prediction/evaluation", tags=["Prediction"])
def prediction_evaluation():

    df = read_csv(
        "test_predictions.csv",
        REPORT_DIR
    )

    return dataframe_records(df)


@app.get("/prediction/importance", tags=["Prediction"])
def feature_importance():

    df = read_csv(
        "feature_importance.csv",
        REPORT_DIR
    )

    return dataframe_records(df)


# =====================================
# ANOMALY DETECTION
# =====================================

@app.get("/anomalies", tags=["Anomalies"])
def anomalies(
    only_anomalies: bool = False
):

    return get_anomalies(only_anomalies)


@app.get("/anomalies/metrics", tags=["Anomalies"])
def anomaly_metrics():

    return read_json("anomaly_metrics.json")


# =====================================
# BLOCKCHAIN ANALYTICS
# =====================================

@app.get("/onchain", tags=["On-chain"])
def onchain(
    chain: str = "ethereum",
    metric: str = "txcount"
):

    chain = chain.lower()

    if chain not in CHAINS:

        raise HTTPException(
            status_code=400,
            detail="Unsupported blockchain"
        )

    return get_onchain_data(
        chain,
        metric
    )


@app.get("/onchain/metrics", tags=["On-chain"])
def onchain_metrics(
    chain: str = "ethereum"
):

    return query_database(
        """
        SELECT DISTINCT metric_key
        FROM chain_metrics
        WHERE origin_key = :chain
        ORDER BY metric_key
        """,
        {"chain": chain.lower()}
    )


# =====================================
# RISK ANALYSIS
# =====================================

@app.get("/risk", tags=["Risk"])
def risk_analysis():

    prediction = read_json(
        "latest_prediction.json"
    )

    return {
        "pool": prediction["pool"],
        "date": prediction["last_observation"],
        "risk_level": prediction["risk_level"],
        "risk_score": prediction["risk_score"],
        "rsi": prediction["rsi"],
        "macd": prediction["macd"],
        "volatility":
            prediction["daily_volatility_7d_percent"],
        "is_anomaly": prediction["is_anomaly"],
        "anomaly_score":
            prediction["anomaly_score"],
        "trend": prediction["trend"],
        "signal": prediction["signal"],
        "disclaimer": prediction["disclaimer"]
    }


# =====================================
# ALERTS
# =====================================

class AlertCreate(BaseModel):

    alert_type: str = Field(
        min_length=1,
        max_length=100
    )

    message: str = Field(
        min_length=1,
        max_length=2000
    )


@app.get("/alerts", tags=["Alerts"])
def alerts(
    limit: int = Query(100, ge=1, le=1000)
):

    return query_database(
        """
        SELECT *
        FROM alerts
        ORDER BY created_at DESC
        LIMIT :limit
        """,
        {"limit": limit}
    )


@app.post(
    "/alerts",
    tags=["Alerts"],
    status_code=201
)
def create_alert(alert: AlertCreate):

    with engine.begin() as connection:

        result = connection.execute(
            text(
                """
                INSERT INTO alerts (
                    alert_type,
                    message
                )
                VALUES (
                    :alert_type,
                    :message
                )
                RETURNING id, created_at,
                    alert_type, message, status
                """
            ),
            alert.model_dump()
        )

        created = dict(
            result.mappings().one()
        )

    return created


@app.patch(
    "/alerts/{alert_id}/read",
    tags=["Alerts"]
)
def mark_alert_as_read(alert_id: int):

    with engine.begin() as connection:

        result = connection.execute(
            text(
                """
                UPDATE alerts
                SET status = 'read'
                WHERE id = :id
                RETURNING id, status
                """
            ),
            {"id": alert_id}
        )

        row = result.mappings().first()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="Alert not found"
            )

        return dict(row)


# =====================================
# DATA REFRESH
# =====================================

@app.post(
    "/refresh",
    tags=["Automation"],
    status_code=202
)
def refresh():

    started = start_refresh()

    if not started:

        raise HTTPException(
            status_code=409,
            detail="Refresh already running"
        )

    return {
        "message": "Data refresh started",
        "status": "running"
    }


@app.get("/refresh/status", tags=["Automation"])
def refresh_status():

    return get_status()

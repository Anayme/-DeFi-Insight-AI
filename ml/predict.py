
import json
import joblib
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "ml" / "saved_models"
REPORT_DIR = ROOT / "reports"

prediction_bundle = joblib.load(
    MODEL_DIR / "prediction_model.joblib"
)

anomaly_bundle = joblib.load(
    MODEL_DIR / "anomaly_model.joblib"
)

latest = pd.read_csv(
    DATA_DIR / "latest_features.csv"
)

prediction_model = prediction_bundle["model"]
prediction_features = prediction_bundle["features"]

anomaly_model = anomaly_bundle["model"]
anomaly_features = anomaly_bundle["features"]

last_date = pd.to_datetime(
    latest["date"].iloc[0],
    utc=True
)

prediction_date = last_date + pd.Timedelta(days=1)

current_close = float(latest["close"].iloc[0])

predicted_return = float(
    prediction_model.predict(
        latest[prediction_features]
    )[0]
)

predicted_price = current_close * (
    1 + predicted_return
)

selected_method = prediction_bundle["selected_method"]

reference_forecast = (
    predicted_price
    if selected_method == "random_forest"
    else current_close
)

rsi = float(latest["rsi_14"].iloc[0])

macd = float(latest["macd"].iloc[0])

macd_signal = float(
    latest["macd_signal"].iloc[0]
)

volatility = float(
    latest["volatility_7d"].iloc[0]
)

is_anomaly = bool(
    anomaly_model.predict(
        latest[anomaly_features]
    )[0] == -1
)

anomaly_score = float(
    -anomaly_model.decision_function(
        latest[anomaly_features]
    )[0]
)

# Trend analysis

if predicted_return > 0.01:
    trend = "Bullish"

elif predicted_return < -0.01:
    trend = "Bearish"

else:
    trend = "Neutral"

# Experimental risk assessment

risk_score = 0

if volatility >= 0.05:
    risk_score += 2

elif volatility >= 0.025:
    risk_score += 1

if is_anomaly:
    risk_score += 2

if rsi >= 70 or rsi <= 30:
    risk_score += 1

if risk_score >= 3:
    risk_level = "High"

elif risk_score >= 1:
    risk_level = "Moderate"

else:
    risk_level = "Low"

# Rule-based analytical signal

if is_anomaly or risk_level == "High":
    signal = "WAIT"

elif rsi < 30 and macd > macd_signal:
    signal = "BUY_CANDIDATE"

elif rsi > 70 and macd < macd_signal:
    signal = "SELL_CANDIDATE"

else:
    signal = "WAIT"

result = {
    "pool": "WETH/USDC",
    "network": "Ethereum",
    "source": "Uniswap V3 via GeckoTerminal",
    "last_observation": last_date.date().isoformat(),
    "prediction_date": prediction_date.date().isoformat(),
    "current_close": round(current_close, 4),
    "predicted_close": round(predicted_price, 4),
    "predicted_change_percent":
        round(predicted_return * 100, 4),
    "baseline_close": round(current_close, 4),
    "selected_method": selected_method,
    "reference_forecast": round(reference_forecast, 4),
    "trend": trend,
    "rsi": round(rsi, 4),
    "macd": round(macd, 4),
    "macd_signal": round(macd_signal, 4),
    "daily_volatility_7d_percent":
        round(volatility * 100, 4),
    "is_anomaly": is_anomaly,
    "anomaly_score": round(anomaly_score, 6),
    "risk_score": risk_score,
    "risk_level": risk_level,
    "signal": signal,
    "disclaimer":
        "Experimental academic analysis, not financial advice."
}

print("\n=== DEFI INSIGHT AI ===")

for key, value in result.items():
    print(f"{key}: {value}")

with open(
    REPORT_DIR / "latest_prediction.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(result, f, indent=2)

print("\nPREDICTION SAVED SUCCESSFULLY!")

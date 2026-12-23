
import json
import joblib
import pandas as pd

from pathlib import Path
from sklearn.ensemble import IsolationForest

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "ml" / "saved_models"
REPORT_DIR = ROOT / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

df = pd.read_csv(
    DATA_DIR / "uniswap_features.csv"
)

df["date"] = pd.to_datetime(
    df["date"],
    utc=True
)

df = df.sort_values("date").reset_index(drop=True)

FEATURES = [
    "return_1d",
    "return_7d",
    "volume_change",
    "volatility_7d",
    "price_range",
    "rsi_14"
]

X = df[FEATURES]

split = int(len(df) * 0.70)

X_train = X.iloc[:split]
X_test = X.iloc[split:]

model = IsolationForest(
    n_estimators=200,
    contamination=0.05,
    random_state=42,
    n_jobs=-1
)

print("Training Isolation Forest...")

model.fit(X_train)

df["anomaly_prediction"] = model.predict(X)

df["anomaly_score"] = -model.decision_function(X)

df["is_anomaly"] = (
    df["anomaly_prediction"] == -1
).astype(int)

df["evaluation_period"] = "training"
df.loc[split:, "evaluation_period"] = "test"

test = df.iloc[split:].copy()

anomalies = df[df["is_anomaly"] == 1]

test_anomalies = test[test["is_anomaly"] == 1]

print("\n=== ISOLATION FOREST RESULTS ===")

print("Total observations:", len(df))
print("Training observations:", len(X_train))
print("Test observations:", len(X_test))

print("Total anomalies:", len(anomalies))

print(
    "Global anomaly rate:",
    round(df["is_anomaly"].mean() * 100, 2),
    "%"
)

print("Test anomalies:", len(test_anomalies))

print(
    "Test anomaly rate:",
    round(test["is_anomaly"].mean() * 100, 2),
    "%"
)

print("\n=== TOP DETECTED ANOMALIES ===")

columns = [
    "date",
    "close",
    "return_1d",
    "volume_change",
    "anomaly_score"
]

print(
    anomalies.sort_values(
        "anomaly_score",
        ascending=False
    )[columns].head(10).to_string(index=False)
)

df.to_csv(
    DATA_DIR / "anomaly_results.csv",
    index=False
)

anomalies.to_csv(
    REPORT_DIR / "detected_anomalies.csv",
    index=False
)

metrics = {
    "model": "IsolationForest",
    "features": FEATURES,
    "contamination": 0.05,
    "total_observations": len(df),
    "training_observations": len(X_train),
    "test_observations": len(X_test),
    "total_anomalies": len(anomalies),
    "test_anomalies": len(test_anomalies),
    "anomaly_rate_percent":
        float(df["is_anomaly"].mean() * 100),
    "test_anomaly_rate_percent":
        float(test["is_anomaly"].mean() * 100)
}

with open(
    REPORT_DIR / "anomaly_metrics.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(metrics, f, indent=2)

joblib.dump(
    {
        "model": model,
        "features": FEATURES,
        "training_end_date":
            df.iloc[split - 1]["date"].isoformat()
    },
    MODEL_DIR / "anomaly_model.joblib"
)

print("\nANOMALY MODEL SAVED SUCCESSFULLY!")

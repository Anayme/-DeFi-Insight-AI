
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

REPORT_DIR = ROOT / "reports"
DATA_DIR = ROOT / "data" / "processed"

FIGURE_DIR = REPORT_DIR / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

# Actual vs predicted prices

predictions = pd.read_csv(
    REPORT_DIR / "test_predictions.csv"
)

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=predictions["date"],
    y=predictions["actual_close"],
    name="Actual price",
    mode="lines+markers"
))

fig.add_trace(go.Scatter(
    x=predictions["date"],
    y=predictions["predicted_close"],
    name="Random Forest",
    mode="lines+markers"
))

fig.add_trace(go.Scatter(
    x=predictions["date"],
    y=predictions["baseline_close"],
    name="Naive baseline",
    mode="lines",
    line=dict(dash="dash")
))

fig.update_layout(
    title="WETH/USDC - Daily Price Prediction",
    template="plotly_dark",
    xaxis_title="Date",
    yaxis_title="Price (USD)",
    hovermode="x unified"
)

fig.write_html(
    FIGURE_DIR / "prediction_comparison.html"
)

# Feature importance

importance = pd.read_csv(
    REPORT_DIR / "feature_importance.csv"
)

fig = px.bar(
    importance.sort_values("importance"),
    x="importance",
    y="feature",
    orientation="h",
    title="Random Forest - Feature Importance",
    template="plotly_dark"
)

fig.write_html(
    FIGURE_DIR / "feature_importance.html"
)

# Anomaly detection

df = pd.read_csv(
    DATA_DIR / "anomaly_results.csv"
)

anomalies = df[df["is_anomaly"] == 1]

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=df["date"],
    y=df["close"],
    mode="lines",
    name="WETH closing price"
))

fig.add_trace(go.Scatter(
    x=anomalies["date"],
    y=anomalies["close"],
    mode="markers",
    name="Detected anomalies",
    marker=dict(
        color="red",
        size=10,
        symbol="diamond"
    )
))

fig.update_layout(
    title="Isolation Forest - Market Anomaly Detection",
    template="plotly_dark",
    xaxis_title="Date",
    yaxis_title="Price (USD)"
)

fig.write_html(
    FIGURE_DIR / "anomaly_detection.html"
)

print("ALL EVALUATION FIGURES GENERATED!")
print("Directory:", FIGURE_DIR)

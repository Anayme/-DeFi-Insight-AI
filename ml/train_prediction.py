
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score
)

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "processed"
MODEL_DIR = ROOT / "ml" / "saved_models"
REPORT_DIR = ROOT / "reports"

MODEL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

DATA_FILE = DATA_DIR / "uniswap_ml_dataset.csv"

df = pd.read_csv(DATA_FILE)

df["date"] = pd.to_datetime(df["date"], utc=True)
df["target_date"] = pd.to_datetime(
    df["target_date"], utc=True
)

df = df.sort_values("date").reset_index(drop=True)

FEATURES = [
    "return_1d",
    "return_7d",
    "rsi_14",
    "macd",
    "macd_signal",
    "volatility_7d",
    "volume_change",
    "price_range",
    "return_lag_1",
    "return_lag_2",
    "return_lag_3",
    "return_lag_7"
]

TARGET = "target_return"

X = df[FEATURES]
y = df[TARGET]

n = len(df)

train_end = int(n * 0.70)
val_end = int(n * 0.85)

X_train = X.iloc[:train_end]
y_train = y.iloc[:train_end]

X_val = X.iloc[train_end:val_end]
y_val = y.iloc[train_end:val_end]

X_test = X.iloc[val_end:]
y_test = y.iloc[val_end:]

train = df.iloc[:train_end]
val = df.iloc[train_end:val_end]
test = df.iloc[val_end:].copy()

print("=== DATASET SPLIT ===")
print("Train:", len(X_train))
print("Validation:", len(X_val))
print("Test:", len(X_test))
print("Features:", len(FEATURES))

print("\nTrain period:")
print(train["date"].min(), "->", train["date"].max())

print("\nValidation period:")
print(val["date"].min(), "->", val["date"].max())

print("\nTest period:")
print(test["date"].min(), "->", test["date"].max())


def evaluate(actual, predicted, current):

    actual = np.asarray(actual)
    predicted = np.asarray(predicted)
    current = np.asarray(current)

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    mape = np.mean(
        np.abs((actual - predicted) / actual)
    ) * 100

    actual_direction = np.sign(actual - current)
    predicted_direction = np.sign(predicted - current)

    direction_accuracy = np.mean(
        actual_direction == predicted_direction
    ) * 100

    return {
        "mae": float(mae),
        "rmse": float(rmse),
        "mape": float(mape),
        "r2": float(r2_score(actual, predicted)),
        "direction_accuracy": float(direction_accuracy)
    }


configs = [
    {
        "n_estimators": 100,
        "max_depth": 3,
        "min_samples_leaf": 5
    },
    {
        "n_estimators": 200,
        "max_depth": 5,
        "min_samples_leaf": 5
    },
    {
        "n_estimators": 200,
        "max_depth": 7,
        "min_samples_leaf": 8
    }
]

best_mae = float("inf")
best_params = None
validation_results = []

baseline_val_mae = mean_absolute_error(
    val["target_close"],
    val["close"]
)

print("\n=== VALIDATION ===")
print(f"Naive baseline MAE: {baseline_val_mae:.4f}")

for params in configs:

    model = RandomForestRegressor(
        **params,
        random_state=42,
        n_jobs=-1
    )

    model.fit(X_train, y_train)

    predicted_return = model.predict(X_val)

    predicted_price = (
        val["close"].to_numpy() *
        (1 + predicted_return)
    )

    mae = mean_absolute_error(
        val["target_close"],
        predicted_price
    )

    validation_results.append({
        "params": params,
        "mae": float(mae)
    })

    print(
        f"Depth={params['max_depth']} | "
        f"MAE={mae:.4f}"
    )

    if mae < best_mae:
        best_mae = mae
        best_params = params

print("\nBest parameters:", best_params)
print("Best validation MAE:", round(best_mae, 4))

selected_method = (
    "random_forest"
    if best_mae < baseline_val_mae
    else "naive_baseline"
)

print("Selected method:", selected_method)

# Refit using training and validation data

evaluation_model = RandomForestRegressor(
    **best_params,
    random_state=42,
    n_jobs=-1
)

evaluation_model.fit(
    X.iloc[:val_end],
    y.iloc[:val_end]
)

predicted_returns = evaluation_model.predict(X_test)

predicted_prices = (
    test["close"].to_numpy() *
    (1 + predicted_returns)
)

baseline_prices = test["close"].to_numpy()

actual_prices = test["target_close"].to_numpy()

rf_metrics = evaluate(
    actual_prices,
    predicted_prices,
    test["close"]
)

baseline_metrics = evaluate(
    actual_prices,
    baseline_prices,
    test["close"]
)

print("\n=== RANDOM FOREST TEST RESULTS ===")

for key, value in rf_metrics.items():
    print(f"{key}: {value:.4f}")

print("\n=== BASELINE TEST RESULTS ===")

for key, value in baseline_metrics.items():
    print(f"{key}: {value:.4f}")

improvement = (
    1 - rf_metrics["mae"] / baseline_metrics["mae"]
) * 100 if baseline_metrics["mae"] > 0 else None

if improvement is not None:
    print(f"\nMAE improvement: {improvement:.2f}%")

results = {
    "model": "RandomForestRegressor",
    "target": TARGET,
    "prediction_horizon": "1 day",
    "pool": "WETH/USDC",
    "train_size": len(X_train),
    "validation_size": len(X_val),
    "test_size": len(X_test),
    "features": FEATURES,
    "best_parameters": best_params,
    "validation_results": validation_results,
    "baseline_validation_mae": float(baseline_val_mae),
    "selected_method": selected_method,
    "random_forest": rf_metrics,
    "baseline": baseline_metrics,
    "mae_improvement_percent": improvement
}

with open(
    REPORT_DIR / "prediction_metrics.json",
    "w",
    encoding="utf-8"
) as f:
    json.dump(results, f, indent=2)

predictions = pd.DataFrame({
    "date": test["target_date"].to_numpy(),
    "previous_close": baseline_prices,
    "actual_close": actual_prices,
    "predicted_close": predicted_prices,
    "baseline_close": baseline_prices
})

predictions.to_csv(
    REPORT_DIR / "test_predictions.csv",
    index=False
)

importance = pd.DataFrame({
    "feature": FEATURES,
    "importance": evaluation_model.feature_importances_
}).sort_values("importance", ascending=False)

importance.to_csv(
    REPORT_DIR / "feature_importance.csv",
    index=False
)

print("\n=== FEATURE IMPORTANCE ===")
print(importance.to_string(index=False))

# Final production model using all labeled data

production_model = RandomForestRegressor(
    **best_params,
    random_state=42,
    n_jobs=-1
)

production_model.fit(X, y)

joblib.dump(
    {
        "model": production_model,
        "features": FEATURES,
        "target": TARGET,
        "selected_method": selected_method,
        "training_last_target_date":
            df["target_date"].max().isoformat()
    },
    MODEL_DIR / "prediction_model.joblib"
)

print("\nPREDICTION MODEL SAVED SUCCESSFULLY!")

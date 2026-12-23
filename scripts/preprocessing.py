import numpy as np
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

UNISWAP_FILE = (
    RAW_DIR / "uniswap" / "weth_usdc_daily.csv"
)

GROWTHEPIE_FILE = (
    RAW_DIR / "growthepie" / "ethereum_fundamentals.csv"
)

COINGECKO_FILE = (
    RAW_DIR / "coingecko" / "defi_market_raw.csv"
)


# =====================================
# 1. UNISWAP DATA
# =====================================

df = pd.read_csv(UNISWAP_FILE)

df["date"] = pd.to_datetime(
    df["date"],
    utc=True
).dt.normalize()

df = (
    df.sort_values("date")
    .drop_duplicates("date", keep="last")
    .reset_index(drop=True)
)

numeric_cols = [
    "open", "high", "low", "close", "volume"
]

for col in numeric_cols:
    df[col] = pd.to_numeric(
        df[col],
        errors="coerce"
    )

print("=== UNISWAP AUDIT ===")
print("Dimensions:", df.shape)
print("Missing values:\n", df.isna().sum())

df = df.replace([np.inf, -np.inf], np.nan)

df = df.dropna(
    subset=numeric_cols + ["date"]
)

df = df[
    (df["open"] > 0) &
    (df["close"] > 0) &
    (df["low"] > 0) &
    (df["high"] >= df[["open", "close"]].max(axis=1)) &
    (df["low"] <= df[["open", "close"]].min(axis=1)) &
    (df["volume"] >= 0)
].copy()

df = df.reset_index(drop=True)

if df.empty:
    raise ValueError("No valid Uniswap observations.")

expected_dates = pd.date_range(
    df["date"].min(),
    df["date"].max(),
    freq="D"
)

missing_dates = expected_dates.difference(df["date"])

print("Missing days:", len(missing_dates))

if len(missing_dates) > 0:
    raise ValueError(
        "Missing daily candles. "
        "Verify the dataset before training."
    )


# =====================================
# 2. FEATURE ENGINEERING
# =====================================

df["return_1d"] = df["close"].pct_change()

df["return_7d"] = df["close"].pct_change(7)

df["sma_7"] = (
    df["close"].rolling(7).mean()
)

df["sma_14"] = (
    df["close"].rolling(14).mean()
)

df["ema_12"] = (
    df["close"].ewm(
        span=12,
        adjust=False
    ).mean()
)

df["ema_26"] = (
    df["close"].ewm(
        span=26,
        adjust=False
    ).mean()
)

# MACD

df["macd"] = df["ema_12"] - df["ema_26"]

df["macd_signal"] = (
    df["macd"].ewm(
        span=9,
        adjust=False
    ).mean()
)

# RSI

delta = df["close"].diff()

gain = delta.clip(lower=0)

loss = -delta.clip(upper=0)

avg_gain = gain.rolling(14).mean()

avg_loss = loss.rolling(14).mean()

rs = avg_gain / avg_loss

df["rsi_14"] = 100 - (100 / (1 + rs))

df.loc[
    (avg_loss == 0) & (avg_gain == 0),
    "rsi_14"
] = 50

# Volatility

df["volatility_7d"] = (
    df["return_1d"].rolling(7).std()
)

df["volume_change"] = (
    df["volume"].pct_change()
)

df["price_range"] = (
    (df["high"] - df["low"]) / df["open"]
)

# Historical lag features

for lag in [1, 2, 3, 7]:

    df[f"close_lag_{lag}"] = (
        df["close"].shift(lag)
    )

    df[f"return_lag_{lag}"] = (
        df["return_1d"].shift(lag)
    )


# =====================================
# 3. TARGET VARIABLES
# =====================================

df["target_date"] = (
    df["date"].shift(-1)
)

df["target_close"] = (
    df["close"].shift(-1)
)

df["target_return"] = (
    df["target_close"] / df["close"] - 1
)

df["target_direction"] = np.where(
    df["target_close"].notna(),
    (df["target_close"] > df["close"]).astype(int),
    np.nan
)

df = df.replace(
    [np.inf, -np.inf],
    np.nan
)

excluded_columns = [
    "target_close",
    "target_return",
    "target_direction",
    "target_date"
]

feature_columns = [
    col for col in df.select_dtypes(
        include="number"
    ).columns
    if col not in excluded_columns
]

df = df.dropna(
    subset=feature_columns
).reset_index(drop=True)


# =====================================
# 4. SAVE LATEST PREDICTION INPUT
# =====================================

latest = df.tail(1).copy()

latest.to_csv(
    PROCESSED_DIR / "latest_features.csv",
    index=False
)


# =====================================
# 5. TRAINING DATASET
# =====================================

training_df = df.dropna(
    subset=["target_close", "target_date"]
).copy()

training_df["target_direction"] = (
    training_df["target_direction"].astype(int)
)

training_df.to_csv(
    PROCESSED_DIR / "uniswap_ml_dataset.csv",
    index=False
)

df.to_csv(
    PROCESSED_DIR / "uniswap_features.csv",
    index=False
)

print("\n=== MACHINE LEARNING DATASET ===")

print("Training dimensions:", training_df.shape)
print("Number of features:", len(feature_columns))
print("Start:", training_df["date"].min())
print("End:", training_df["date"].max())

print("\nFeatures:")
print(feature_columns)

print("\nMissing feature values:")
print(training_df[feature_columns].isna().sum())

print("\nLatest prediction input:")
print(latest[["date", "close", "rsi_14", "macd"]])


# =====================================
# 6. GROWTHEPIE DATA
# =====================================

growth = pd.read_csv(GROWTHEPIE_FILE)

growth["date"] = pd.to_datetime(
    growth["date"],
    utc=True
).dt.normalize()

growth["value"] = pd.to_numeric(
    growth["value"],
    errors="coerce"
)

growth = (
    growth.replace([np.inf, -np.inf], np.nan)
    .dropna(subset=["date", "value"])
    .drop_duplicates(
        ["date", "origin_key", "metric_key"],
        keep="last"
    )
)

growth = growth[
    growth["date"] <
    pd.Timestamp.now(tz="UTC").normalize()
]

growth.to_csv(
    PROCESSED_DIR / "growthepie_clean.csv",
    index=False
)

ethereum = growth[
    growth["origin_key"] == "ethereum"
]

ethereum_daily = ethereum.pivot_table(
    index="date",
    columns="metric_key",
    values="value",
    aggfunc="last"
).reset_index()

ethereum_daily.to_csv(
    PROCESSED_DIR / "ethereum_daily_metrics.csv",
    index=False
)

print("\n=== GROWTHEPIE PROCESSED ===")
print("Dimensions:", growth.shape)
print("Ethereum daily:", ethereum_daily.shape)


# =====================================
# 7. COINGECKO DATA
# =====================================

if COINGECKO_FILE.exists():

    market = pd.read_csv(COINGECKO_FILE)

    market["date"] = pd.to_datetime(
        market["date"],
        utc=True
    )

    market = (
        market.drop_duplicates(
            ["coin_id", "date"],
            keep="last"
        )
        .dropna(
            subset=["price_usd", "volume"]
        )
        .sort_values(["symbol", "date"])
    )

    market = market[
        (market["price_usd"] > 0) &
        (market["volume"] >= 0)
    ]

    market.to_csv(
        PROCESSED_DIR / "coingecko_clean.csv",
        index=False
    )

    print("\n=== COINGECKO PROCESSED ===")
    print("Dimensions:", market.shape)

else:

    print("\nCoinGecko unavailable. Skipping.")


print("\nPREPROCESSING COMPLETED!")
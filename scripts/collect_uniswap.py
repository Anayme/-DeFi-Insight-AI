import json
import requests
import pandas as pd

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "raw" / "uniswap"

DATA_DIR.mkdir(parents=True, exist_ok=True)

BASE_URL = "https://api.geckoterminal.com/api/v2"

NETWORK = "eth"

POOL_ADDRESS = (
    "0x88e6a0c2ddd26feeb64f039a2c41296fcb3f5640"
)

WETH_ADDRESS = (
    "0xc02aaa39b223fe8d0a0e5c4f27ead9083c756cc2"
)

CSV_FILE = DATA_DIR / "weth_usdc_daily.csv"
JSON_FILE = DATA_DIR / "weth_usdc_raw.json"


def collect_uniswap_data():

    url = (
        f"{BASE_URL}/networks/{NETWORK}/"
        f"pools/{POOL_ADDRESS}/ohlcv/day"
    )

    params = {
        "aggregate": 1,
        "limit": 180,
        "currency": "usd",
        "token": WETH_ADDRESS
    }

    print("Downloading Uniswap OHLCV data...")

    response = requests.get(
        url,
        params=params,
        timeout=60
    )

    response.raise_for_status()

    data = response.json()

    candles = data["data"]["attributes"]["ohlcv_list"]

    df = pd.DataFrame(
        candles,
        columns=[
            "timestamp",
            "open",
            "high",
            "low",
            "close",
            "volume"
        ]
    )

    df["date"] = pd.to_datetime(
        df["timestamp"],
        unit="s",
        utc=True
    )

    # Exclude the unfinished current day
    today = pd.Timestamp.now(tz="UTC").normalize()

    df = df[df["date"] < today].copy()

    df["pool_address"] = POOL_ADDRESS
    df["network"] = NETWORK
    df["pair"] = "WETH/USDC"
    df["source"] = "Uniswap V3 via GeckoTerminal"

    df["collected_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    df = df.drop(columns=["timestamp"])

    if df.empty:
        raise ValueError("No completed daily candles.")

    if CSV_FILE.exists():

        old_data = pd.read_csv(CSV_FILE)

        df = pd.concat(
            [old_data, df],
            ignore_index=True
        )

    df["date"] = pd.to_datetime(
        df["date"],
        utc=True
    )

    df = (
        df.drop_duplicates(
            subset=["pool_address", "date"],
            keep="last"
        )
        .sort_values("date")
        .reset_index(drop=True)
    )

    df.to_csv(CSV_FILE, index=False)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)

    return df


if __name__ == "__main__":

    try:

        df = collect_uniswap_data()

        print("Collection successful!")

    except Exception as e:

        print("API unavailable:", e)

        if not CSV_FILE.exists():
            raise

        print("Using local backup.")

        df = pd.read_csv(CSV_FILE)

    print("\n=== UNISWAP DATA ===")
    print("Dimensions:", df.shape)
    print("Start:", df["date"].min())
    print("End:", df["date"].max())

    print(df.tail())

    print("\nSaved to:", CSV_FILE)
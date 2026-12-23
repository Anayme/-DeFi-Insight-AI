import os
import time
import json
import requests
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("COINGECKO_API_KEY")

BASE_URL = os.getenv(
    "COINGECKO_BASE_URL",
    "https://api.coingecko.com/api/v3"
)

HEADERS = {
    "x-cg-demo-api-key": API_KEY
} if API_KEY else {}

DATA_DIR = ROOT / "data" / "raw" / "coingecko"
DATA_DIR.mkdir(parents=True, exist_ok=True)

CSV_FILE = DATA_DIR / "defi_market_raw.csv"

TOKENS = {
    "ethereum": "ETH",
    "uniswap": "UNI",
    "aave": "AAVE",
    "chainlink": "LINK",
    "curve-dao-token": "CRV",
    "compound-governance-token": "COMP"
}


def fetch_token(coin_id, symbol):

    response = requests.get(
        f"{BASE_URL}/coins/{coin_id}/market_chart",
        headers=HEADERS,
        params={
            "vs_currency": "usd",
            "days": 365
        },
        timeout=60
    )

    response.raise_for_status()
    data = response.json()

    prices = pd.DataFrame(
        data["prices"],
        columns=["timestamp", "price_usd"]
    )

    caps = pd.DataFrame(
        data["market_caps"],
        columns=["timestamp", "market_cap"]
    )

    volumes = pd.DataFrame(
        data["total_volumes"],
        columns=["timestamp", "volume"]
    )

    df = prices.merge(
        caps,
        on="timestamp",
        how="outer"
    ).merge(
        volumes,
        on="timestamp",
        how="outer"
    )

    df["date"] = pd.to_datetime(
        df["timestamp"],
        unit="ms",
        utc=True
    )

    df["coin_id"] = coin_id
    df["symbol"] = symbol
    df["source"] = "CoinGecko"

    df["collected_at"] = datetime.now(
        timezone.utc
    ).isoformat()

    with open(
        DATA_DIR / f"{coin_id}_raw.json",
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(data, f)

    return df.drop(columns=["timestamp"])


all_data = []
failed_tokens = []

if CSV_FILE.exists():
    all_data.append(pd.read_csv(CSV_FILE))

for coin_id, symbol in TOKENS.items():

    try:
        print(f"Downloading {symbol}...")

        df_token = fetch_token(coin_id, symbol)

        all_data.append(df_token)

        print(
            f"SUCCESS: {symbol} - "
            f"{len(df_token)} observations"
        )

    except Exception as e:
        failed_tokens.append(symbol)
        print(f"ERROR: {symbol} - {e}")

    time.sleep(5)

if not all_data:
    raise RuntimeError(
        "No API data or local backup available."
    )

df = pd.concat(all_data, ignore_index=True)

df["date"] = pd.to_datetime(
    df["date"],
    utc=True
)

df = (
    df.drop_duplicates(
        subset=["coin_id", "date"],
        keep="last"
    )
    .sort_values(["symbol", "date"])
    .reset_index(drop=True)
)

df.to_csv(CSV_FILE, index=False)

print("\n=== COINGECKO DATA ===")
print("Dimensions:", df.shape)
print("Tokens:", df["symbol"].unique())
print("Start:", df["date"].min())
print("End:", df["date"].max())
print("Failed tokens:", failed_tokens)
print("Saved to:", CSV_FILE)
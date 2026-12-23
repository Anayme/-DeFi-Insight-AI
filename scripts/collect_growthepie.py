import json
import requests
import pandas as pd

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = ROOT / "data" / "raw" / "growthepie"
DATA_DIR.mkdir(parents=True, exist_ok=True)

URL = "https://api.growthepie.com/v1/fundamentals.json"

CSV_FILE = DATA_DIR / "ethereum_fundamentals.csv"
JSON_FILE = DATA_DIR / "fundamentals_raw.json"

CHAINS = [
    "ethereum",
    "arbitrum",
    "optimism",
    "base"
]


def collect_growthepie_data():

    print("Downloading growthepie data...")

    response = requests.get(
        URL,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    df = pd.DataFrame(data)

    required = [
        "date",
        "origin_key",
        "metric_key",
        "value"
    ]

    if not set(required).issubset(df.columns):
        raise ValueError("Unexpected API format.")

    df = df[df["origin_key"].isin(CHAINS)].copy()

    df["date"] = pd.to_datetime(
        df["date"],
        utc=True
    )

    df["value"] = pd.to_numeric(
        df["value"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["date", "value"]
    )

    if df.empty:
        raise ValueError("No selected chain data.")

    df["source"] = "growthepie"

    if CSV_FILE.exists():

        previous = pd.read_csv(CSV_FILE)

        df = pd.concat(
            [previous, df],
            ignore_index=True
        )

    df["date"] = pd.to_datetime(
        df["date"],
        utc=True
    )

    df = (
        df.drop_duplicates(
            subset=[
                "date",
                "origin_key",
                "metric_key"
            ],
            keep="last"
        )
        .sort_values(
            ["origin_key", "metric_key", "date"]
        )
        .reset_index(drop=True)
    )

    df.to_csv(CSV_FILE, index=False)

    with open(JSON_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)

    return df


if __name__ == "__main__":

    try:

        df = collect_growthepie_data()

        print("Collection successful!")

    except Exception as e:

        print("API unavailable:", e)

        if not CSV_FILE.exists():
            raise

        print("Using local backup.")

        df = pd.read_csv(CSV_FILE)

    print("\n=== GROWTHEPIE DATA ===")

    print("Dimensions:", df.shape)

    print("\nAvailable chains:")
    print(df["origin_key"].unique())

    print("\nAvailable metrics:")
    print(sorted(df["metric_key"].unique()))

    print("\nDate range:")
    print(df["date"].min(), "->", df["date"].max())

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nSaved to:", CSV_FILE)
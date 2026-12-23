
import requests

BASE_URL = "http://127.0.0.1:8000"

ENDPOINTS = [
    "/",
    "/health",
    "/market",
    "/market/history?symbol=ETH&days=30",
    "/pool/ohlcv",
    "/pool/indicators",
    "/prediction/latest",
    "/prediction/history",
    "/prediction/metrics",
    "/prediction/evaluation",
    "/prediction/importance",
    "/anomalies",
    "/anomalies?only_anomalies=true",
    "/anomalies/metrics",
    "/onchain?chain=ethereum&metric=txcount",
    "/onchain/metrics?chain=ethereum",
    "/risk",
    "/alerts",
    "/refresh/status"
]

passed = 0
failed = 0

print("=== DEFI INSIGHT AI - API TESTS ===\n")

for endpoint in ENDPOINTS:

    try:

        response = requests.get(
            BASE_URL + endpoint,
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if endpoint == "/health":

            assert data["status"] == "healthy"

        if endpoint == "/market":

            assert len(data) == 6

        if endpoint == "/prediction/latest":

            assert "predicted_close" in data

        print(
            f"PASS | {response.status_code} | "
            f"{endpoint}"
        )

        passed += 1

    except Exception as error:

        print(
            f"FAIL | {endpoint} | {error}"
        )

        failed += 1

print("\n=== TEST SUMMARY ===")
print("Total tests:", len(ENDPOINTS))
print("Passed:", passed)
print("Failed:", failed)

if failed:
    raise SystemExit(1)

print("\nALL API TESTS PASSED!")

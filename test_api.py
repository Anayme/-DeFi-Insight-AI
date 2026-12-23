import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_KEY = os.getenv("COINGECKO_API_KEY")
BASE_URL = os.getenv("COINGECKO_BASE_URL")

headers = {
    "x-cg-demo-api-key": API_KEY
}

response = requests.get(
    f"{BASE_URL}/ping",
    headers=headers,
    timeout=30
)

print("Status code:", response.status_code)
print("Response:", response.json())
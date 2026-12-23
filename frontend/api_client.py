
import os
import requests
import streamlit as st

from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

BASE_URL = os.getenv(
    "API_BASE_URL",
    "http://127.0.0.1:8000"
).rstrip("/")


@st.cache_data(ttl=60, show_spinner=False)
def api_get(endpoint, params=None):

    response = requests.get(
        f"{BASE_URL}{endpoint}",
        params=params,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def api_post(endpoint, payload=None):

    response = requests.post(
        f"{BASE_URL}{endpoint}",
        json=payload,
        timeout=30
    )

    response.raise_for_status()

    st.cache_data.clear()

    return response.json()


def api_patch(endpoint):

    response = requests.patch(
        f"{BASE_URL}{endpoint}",
        timeout=30
    )

    response.raise_for_status()

    st.cache_data.clear()

    return response.json()


def check_api():

    try:

        response = requests.get(
            f"{BASE_URL}/health",
            timeout=5
        )

        response.raise_for_status()

        return response.json()

    except requests.RequestException:

        return {
            "status": "offline",
            "database": "unavailable"
        }

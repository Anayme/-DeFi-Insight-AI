
import os

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]

load_dotenv(ROOT / ".env")

engine = create_engine(
    os.environ["DATABASE_URL"],
    pool_pre_ping=True
)

query = """
CREATE TABLE IF NOT EXISTS alert_rules (
    id BIGSERIAL PRIMARY KEY,

    symbol VARCHAR(30) NOT NULL,

    condition_type VARCHAR(30) NOT NULL
        CHECK (
            condition_type IN (
                'price_above',
                'price_below',
                'volatility_above'
            )
        ),

    threshold DOUBLE PRECISION NOT NULL
        CHECK (threshold > 0),

    enabled BOOLEAN NOT NULL DEFAULT TRUE,

    last_triggered_at TIMESTAMPTZ,

    last_checked_at TIMESTAMPTZ,

    last_value DOUBLE PRECISION,

    condition_met BOOLEAN NOT NULL DEFAULT FALSE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP,

    UNIQUE (symbol, condition_type, threshold)
)
"""

with engine.begin() as conn:

    conn.execute(text(query))

print("Alert rules table created successfully!")

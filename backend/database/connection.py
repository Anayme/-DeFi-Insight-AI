
import os

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing.")

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)


def test_connection():

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT current_database()")
        )

        database = result.scalar()

        print("PostgreSQL connection successful!")
        print("Database:", database)


if __name__ == "__main__":
    test_connection()


from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from backend.database.connection import engine
from backend.services.data_service import read_json


router = APIRouter(
    prefix="/alert-rules",
    tags=["Personalized Alerts"]
)

TOKENS = [
    "ETH", "UNI", "AAVE",
    "LINK", "CRV", "COMP"
]


class AlertRuleCreate(BaseModel):

    symbol: str

    condition_type: Literal[
        "price_above",
        "price_below",
        "volatility_above"
    ]

    threshold: float = Field(
        gt=0,
        allow_inf_nan=False
    )


class AlertRuleUpdate(BaseModel):

    enabled: bool


@router.get("")
def get_rules():

    with engine.connect() as conn:

        rows = conn.execute(
            text("""
                SELECT *
                FROM alert_rules
                ORDER BY created_at DESC
            """)
        ).mappings().all()

        return [dict(row) for row in rows]


@router.post("", status_code=201)
def create_rule(rule: AlertRuleCreate):

    symbol = rule.symbol.upper().strip()

    if rule.condition_type == "volatility_above":

        symbol = "WETH/USDC"

    elif symbol not in TOKENS:

        raise HTTPException(
            status_code=400,
            detail="Unsupported token"
        )

    try:

        with engine.begin() as conn:

            row = conn.execute(
                text("""
                    INSERT INTO alert_rules (
                        symbol,
                        condition_type,
                        threshold
                    )
                    VALUES (
                        :symbol,
                        :condition_type,
                        :threshold
                    )
                    RETURNING *
                """),
                {
                    "symbol": symbol,
                    "condition_type": rule.condition_type,
                    "threshold": rule.threshold
                }
            ).mappings().one()

            return dict(row)

    except IntegrityError:

        raise HTTPException(
            status_code=409,
            detail="An identical rule already exists"
        )


@router.patch("/{rule_id}")
def update_rule(
    rule_id: int,
    rule: AlertRuleUpdate
):

    with engine.begin() as conn:

        row = conn.execute(
            text("""
                UPDATE alert_rules
                SET enabled = :enabled
                WHERE id = :id
                RETURNING *
            """),
            {
                "enabled": rule.enabled,
                "id": rule_id
            }
        ).mappings().first()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="Rule not found"
            )

        return dict(row)


@router.delete("/{rule_id}")
def delete_rule(rule_id: int):

    with engine.begin() as conn:

        row = conn.execute(
            text("""
                DELETE FROM alert_rules
                WHERE id = :id
                RETURNING id
            """),
            {"id": rule_id}
        ).first()

        if row is None:

            raise HTTPException(
                status_code=404,
                detail="Rule not found"
            )

    return {
        "message": "Alert rule deleted",
        "id": rule_id
    }


@router.post("/evaluate")
def evaluate_rules():

    checked = 0
    triggered = 0
    skipped = 0

    notifications = []

    with engine.begin() as conn:

        rules = conn.execute(
            text("""
                SELECT *
                FROM alert_rules
                WHERE enabled = TRUE
                ORDER BY id
                FOR UPDATE
            """)
        ).mappings().all()

        prediction = None

        if any(
            rule["condition_type"] == "volatility_above"
            for rule in rules
        ):

            prediction = read_json(
                "latest_prediction.json"
            )

        for rule in rules:

            condition = rule["condition_type"]
            threshold = float(rule["threshold"])

            if condition == "volatility_above":

                current_value = float(
                    prediction[
                        "daily_volatility_7d_percent"
                    ]
                )

                observation_date = prediction[
                    "last_observation"
                ]

                unit = "%"

            else:

                market = conn.execute(
                    text("""
                        SELECT price_usd, date
                        FROM market_prices
                        WHERE symbol = :symbol
                          AND price_usd IS NOT NULL
                        ORDER BY date DESC
                        LIMIT 1
                    """),
                    {"symbol": rule["symbol"]}
                ).mappings().first()

                if market is None:

                    skipped += 1
                    continue

                current_value = float(
                    market["price_usd"]
                )

                observation_date = str(
                    market["date"]
                )

                unit = " USD"

            if condition == "price_below":

                condition_met = (
                    current_value < threshold
                )

                operator = "below"

            else:

                condition_met = (
                    current_value > threshold
                )

                operator = "above"

            checked += 1

            if (
                condition_met
                and not rule["condition_met"]
            ):

                message = (
                    f"Rule #{rule['id']} | "
                    f"{rule['symbol']} | "
                    f"Current value: "
                    f"{current_value:.4f}{unit} | "
                    f"Threshold: {threshold}{unit} | "
                    f"Condition: {operator} | "
                    f"Observation: {observation_date}"
                )

                conn.execute(
                    text("""
                        INSERT INTO alerts (
                            alert_type,
                            message
                        )
                        VALUES (
                            'PERSONALIZED_ALERT',
                            :message
                        )
                    """),
                    {"message": message}
                )

                conn.execute(
                    text("""
                        UPDATE alert_rules
                        SET last_triggered_at = NOW()
                        WHERE id = :id
                    """),
                    {"id": rule["id"]}
                )

                triggered += 1
                notifications.append(message)

            conn.execute(
                text("""
                    UPDATE alert_rules
                    SET
                        last_checked_at = NOW(),
                        last_value = :value,
                        condition_met = :condition_met
                    WHERE id = :id
                """),
                {
                    "value": current_value,
                    "condition_met": condition_met,
                    "id": rule["id"]
                }
            )

    return {
        "status": "success",
        "checked_rules": checked,
        "triggered_alerts": triggered,
        "skipped_rules": skipped,
        "notifications": notifications
    }

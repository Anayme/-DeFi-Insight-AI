
from html import escape

import requests
import streamlit as st

from api_client import BASE_URL, api_get, api_post


TOKENS = ["ETH", "UNI", "AAVE", "LINK", "CRV", "COMP"]

CONDITIONS = {
    "Price falls below": "price_below",
    "Price rises above": "price_above",
    "Volatility exceeds": "volatility_above"
}


def rule_metric(label, value, detail=""):

    st.markdown(
        '<div class="kpi-card">'
        f'<div class="kpi-label">{escape(str(label))}</div>'
        f'<div class="kpi-value">{escape(str(value))}</div>'
        f'<div class="kpi-detail">{escape(str(detail))}</div>'
        '</div>',
        unsafe_allow_html=True
    )


def personalized_alerts_panel():

    st.markdown("### Personalized alerts")

    st.caption(
        "Define your own price and volatility monitoring rules."
    )

    if "custom_alert_feedback" in st.session_state:

        st.success(
            st.session_state.pop("custom_alert_feedback")
        )

    with st.container(border=True):

        st.markdown("#### Create alert rule")

        selected_condition = st.selectbox(
            "Alert condition",
            list(CONDITIONS.keys()),
            key="custom_condition"
        )

        condition_type = CONDITIONS[selected_condition]

        with st.form("custom_alert_form"):

            left, right = st.columns(2)

            if condition_type == "volatility_above":

                symbol = "WETH/USDC"

                left.text_input(
                    "Liquidity pool",
                    value=symbol,
                    disabled=True
                )

                threshold = right.number_input(
                    "Volatility threshold (%)",
                    min_value=0.01,
                    value=5.0,
                    step=0.1
                )

            else:

                symbol = left.selectbox(
                    "Asset",
                    TOKENS
                )

                threshold = right.number_input(
                    "Price threshold (USD)",
                    min_value=0.000001,
                    value=1500.0,
                    step=0.01,
                    format="%.6f"
                )

            submitted = st.form_submit_button(
                "Create alert rule",
                type="primary",
                use_container_width=True
            )

            if submitted:

                try:

                    api_post(
                        "/alert-rules",
                        {
                            "symbol": symbol,
                            "condition_type": condition_type,
                            "threshold": threshold
                        }
                    )

                    st.session_state[
                        "custom_alert_feedback"
                    ] = "Alert rule created successfully."

                    st.cache_data.clear()
                    st.rerun()

                except requests.RequestException as error:

                    if (
                        error.response is not None
                        and error.response.status_code == 409
                    ):

                        st.warning(
                            "An identical rule already exists."
                        )

                    else:

                        st.error(str(error))

    if st.button(
        "Evaluate rules now",
        key="evaluate_custom_rules"
    ):

        try:

            result = api_post("/alert-rules/evaluate")

            st.session_state["custom_alert_feedback"] = (
                f"{result['checked_rules']} rules checked | "
                f"{result['triggered_alerts']} new alerts"
            )

            st.cache_data.clear()
            st.rerun()

        except requests.RequestException as error:

            st.error(str(error))

    rules = api_get("/alert-rules")

    active_rules = [
        rule for rule in rules if rule["enabled"]
    ]

    triggered_rules = [
        rule for rule in active_rules
        if rule["condition_met"]
    ]

    c1, c2, c3 = st.columns(3)

    with c1:

        rule_metric(
            "Total rules",
            len(rules),
            "Configured conditions"
        )

    with c2:

        rule_metric(
            "Active rules",
            len(active_rules),
            "Monitoring enabled"
        )

    with c3:

        rule_metric(
            "Conditions met",
            len(triggered_rules),
            "Active satisfied conditions"
        )

    st.markdown("#### Configured rules")

    if not rules:

        st.info("No personalized rules configured.")

        return

    for rule in rules:

        operator = (
            "<"
            if rule["condition_type"] == "price_below"
            else ">"
        )

        unit = (
            "%"
            if rule["condition_type"] == "volatility_above"
            else " USD"
        )

        status = (
            "ACTIVE"
            if rule["enabled"]
            else "DISABLED"
        )

        status_color = (
            "#43E7B0"
            if rule["enabled"]
            else "#8290A5"
        )

        with st.container(border=True):

            left, middle, right = st.columns([3, 1, 1])

            with left:

                rule_title = (
                    f"{rule['symbol']} {operator} "
                    f"{rule['threshold']:.4f}{unit}"
                )

                st.markdown(
                    '<div style="font-size:18px;'
                    'font-weight:650;color:#E8EDF5;">'
                    f'{escape(rule_title)}</div>'
                    f'<div style="color:{status_color};'
                    'font-size:11px;margin-top:7px;">'
                    f'● {status} | RULE #{rule["id"]}'
                    '</div>',
                    unsafe_allow_html=True
                )

                if rule["last_value"] is not None:

                    st.caption(
                        "Last observed value: "
                        f"{rule['last_value']:.4f}{unit}"
                    )

                if (
                    rule["enabled"]
                    and rule["condition_met"]
                ):

                    st.markdown(
                        '<span style="color:#FBBF24;'
                        'font-size:12px;">'
                        '● Condition satisfied'
                        '</span>',
                        unsafe_allow_html=True
                    )

                if rule.get("last_triggered_at"):

                    st.caption(
                        "Last triggered: "
                        f"{rule['last_triggered_at']}"
                    )

                if rule.get("last_checked_at"):

                    st.caption(
                        "Last checked: "
                        f"{rule['last_checked_at']}"
                    )

            with middle:

                button_label = (
                    "Disable"
                    if rule["enabled"]
                    else "Enable"
                )

                if st.button(
                    button_label,
                    key=f"toggle_rule_{rule['id']}",
                    use_container_width=True
                ):

                    try:

                        response = requests.patch(
                            f"{BASE_URL}/alert-rules/{rule['id']}",
                            json={
                                "enabled": not rule["enabled"]
                            },
                            timeout=30
                        )

                        response.raise_for_status()

                        st.cache_data.clear()
                        st.rerun()

                    except requests.RequestException as error:

                        st.error(str(error))

            with right:

                confirmed = st.checkbox(
                    "Confirm",
                    key=f"confirm_rule_{rule['id']}"
                )

                if st.button(
                    "Delete",
                    key=f"delete_rule_{rule['id']}",
                    disabled=not confirmed,
                    use_container_width=True
                ):

                    try:

                        response = requests.delete(
                            f"{BASE_URL}/alert-rules/{rule['id']}",
                            timeout=30
                        )

                        response.raise_for_status()

                        st.cache_data.clear()
                        st.rerun()

                    except requests.RequestException as error:

                        st.error(str(error))

    st.caption(
        "Monitoring is based on the latest saved market "
        "observations. Prices are not necessarily real-time."
    )

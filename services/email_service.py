import os
import time
from datetime import datetime, timedelta
import requests
import pandas as pd

BREVO_API = "https://api.brevo.com/v3"


def _get_secret(key, default=None):
    try:
        import streamlit as st
        if key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    from dotenv import load_dotenv
    load_dotenv()
    return os.getenv(key, default)


def _headers() -> dict:
    api_key = _get_secret("BREVO_API_KEY")
    if not api_key:
        raise ValueError("BREVO_API_KEY が設定されていません")
    return {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": api_key,
    }


def send_campaign(
    recipients: pd.DataFrame,
    subject: str,
    html_body: str,
    campaign_name: str,
) -> dict:
    """全購読者にキャンペーンメールを送信する"""
    sender_email = _get_secret("SENDER_EMAIL")
    sender_name = _get_secret("SENDER_NAME", "")
    email_col = _get_secret("EMAIL_COLUMN", "email")
    name_col = _get_secret("NAME_COLUMN", "name")

    if not sender_email:
        raise ValueError("SENDER_EMAIL が設定されていません")

    tag = f"campaign_{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"

    success_count = 0
    error_count = 0
    errors = []

    for _, row in recipients.iterrows():
        email = str(row.get(email_col, "")).strip()
        name = str(row.get(name_col, "")) if name_col in row else ""

        if not email:
            continue

        personalized_subject = subject.replace("{{name}}", name)
        personalized_body = html_body.replace("{{name}}", name)

        payload = {
            "sender": {"name": sender_name, "email": sender_email},
            "to": [{"email": email, "name": name}],
            "subject": personalized_subject,
            "htmlContent": personalized_body,
            "tags": [tag],
        }

        try:
            resp = requests.post(f"{BREVO_API}/smtp/email", json=payload, headers=_headers())
            resp.raise_for_status()
            success_count += 1
            time.sleep(0.1)
        except Exception as e:
            error_count += 1
            errors.append({"email": email, "error": str(e)})

    return {
        "tag": tag,
        "success_count": success_count,
        "error_count": error_count,
        "errors": errors,
    }


def get_campaign_stats(tag: str) -> dict:
    """タグ名でBrevoの送信統計を取得する"""
    end_date = datetime.utcnow().strftime("%Y-%m-%d")
    start_date = (datetime.utcnow() - timedelta(days=90)).strftime("%Y-%m-%d")

    resp = requests.get(
        f"{BREVO_API}/smtp/statistics/aggregatedReport",
        headers=_headers(),
        params={"startDate": start_date, "endDate": end_date, "tags": tag},
    )
    resp.raise_for_status()
    data = resp.json()

    return {
        "delivered": data.get("delivered", 0),
        "opens": data.get("opens", 0),
        "unique_opens": data.get("uniqueOpens", 0),
        "clicks": data.get("clicks", 0),
        "unique_clicks": data.get("uniqueClicks", 0),
        "bounces": data.get("hardBounces", 0) + data.get("softBounces", 0),
        "unsubscribes": data.get("unsubscribed", 0),
    }

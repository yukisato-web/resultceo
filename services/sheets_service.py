import os
import json
import pandas as pd
from google.oauth2 import service_account
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/spreadsheets.readonly"]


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


def _get_credentials():
    try:
        import streamlit as st
        if "GOOGLE_CREDENTIALS" in st.secrets:
            raw = st.secrets["GOOGLE_CREDENTIALS"]
            info = json.loads(raw) if isinstance(raw, str) else dict(raw)
            return service_account.Credentials.from_service_account_info(info, scopes=SCOPES)
    except Exception:
        pass

    from dotenv import load_dotenv
    load_dotenv()
    credentials_file = os.getenv("GOOGLE_SHEETS_CREDENTIALS_FILE", "credentials.json")
    return service_account.Credentials.from_service_account_file(credentials_file, scopes=SCOPES)


def get_subscribers() -> pd.DataFrame:
    """Googleスプレッドシートから有効な購読者一覧を取得する"""
    spreadsheet_id = _get_secret("GOOGLE_SPREADSHEET_ID")
    sheet_name = _get_secret("GOOGLE_SHEET_NAME", "Sheet1")
    email_col = _get_secret("EMAIL_COLUMN", "email")
    name_col = _get_secret("NAME_COLUMN", "name")

    if not spreadsheet_id:
        raise ValueError("GOOGLE_SPREADSHEET_ID が設定されていません")

    credentials = _get_credentials()
    service = build("sheets", "v4", credentials=credentials)

    result = (
        service.spreadsheets()
        .values()
        .get(spreadsheetId=spreadsheet_id, range=sheet_name)
        .execute()
    )

    values = result.get("values", [])
    if not values:
        return pd.DataFrame(columns=[email_col, name_col])

    headers = values[0]
    rows = values[1:]
    padded = [r + [""] * (len(headers) - len(r)) for r in rows]
    df = pd.DataFrame(padded, columns=headers)

    if "active" in df.columns:
        df = df[df["active"].str.strip().str.lower().isin(["true", "yes", "1", "○", "有効"])]

    if email_col not in df.columns:
        raise ValueError(
            f"スプレッドシートに '{email_col}' 列が見つかりません。"
            f"実際の列名: {list(df.columns)}\n"
            f"EMAIL_COLUMN を正しい列名に変更してください。"
        )

    df = df[df[email_col].str.strip() != ""].copy()
    df[email_col] = df[email_col].str.strip()

    return df.reset_index(drop=True)

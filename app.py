import streamlit as st
import pandas as pd
from datetime import datetime
from database import init_db, SessionLocal, Campaign, Template
from scheduler import start_scheduler

init_db()
start_scheduler()

st.set_page_config(
    page_title="メルマガ配信システム",
    page_icon="📧",
    layout="wide",
)

st.title("📧 メルマガ配信システム")

# --- KPI ---
db = SessionLocal()
try:
    total_campaigns = db.query(Campaign).count()
    sent_campaigns = db.query(Campaign).filter(Campaign.status == "sent").count()
    scheduled_campaigns = db.query(Campaign).filter(Campaign.status == "scheduled").count()
    total_templates = db.query(Template).count()
finally:
    db.close()

c1, c2, c3, c4 = st.columns(4)
c1.metric("総キャンペーン数", total_campaigns)
c2.metric("送信済み", sent_campaigns)
c3.metric("送信予定", scheduled_campaigns)
c4.metric("テンプレート数", total_templates)

st.divider()

# --- 最近のキャンペーン ---
st.subheader("最近のキャンペーン")

STATUS_LABELS = {
    "draft": "下書き",
    "scheduled": "送信予定",
    "sending": "送信中",
    "sent": "送信済み",
    "failed": "失敗",
}

db = SessionLocal()
try:
    campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).limit(10).all()

    if campaigns:
        rows = [
            {
                "キャンペーン名": c.name,
                "ステータス": STATUS_LABELS.get(c.status, c.status),
                "送信予定日時": c.scheduled_at.strftime("%Y-%m-%d %H:%M") if c.scheduled_at else "—",
                "送信日時": c.sent_at.strftime("%Y-%m-%d %H:%M") if c.sent_at else "—",
                "送信件数": c.recipient_count or "—",
            }
            for c in campaigns
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("まだキャンペーンがありません。左メニューの「キャンペーン作成」から始めてください。")
finally:
    db.close()

st.divider()
st.caption("左のサイドバーからページを切り替えてください。")

import streamlit as st
import pandas as pd
from database import init_db, SessionLocal, Campaign
from services.email_service import get_campaign_stats

init_db()

st.set_page_config(page_title="統計・分析", page_icon="📊", layout="wide")
st.title("📊 統計・分析")

db = SessionLocal()
try:
    campaigns = (
        db.query(Campaign)
        .filter(Campaign.status == "sent", Campaign.sendgrid_category.isnot(None))
        .order_by(Campaign.sent_at.desc())
        .all()
    )
finally:
    db.close()

if not campaigns:
    st.info("送信済みのキャンペーンがありません。")
    st.stop()

selected_name = st.selectbox(
    "キャンペーンを選択",
    [c.name for c in campaigns],
)
selected = next(c for c in campaigns if c.name == selected_name)

if st.button("📈 統計を取得", type="primary"):
    with st.spinner("Brevoからデータを取得中..."):
        try:
            stats = get_campaign_stats(selected.sendgrid_category)
        except Exception as e:
            st.error(f"統計の取得に失敗しました: {e}")
            st.stop()

    delivered = stats.get("delivered", 0)
    unique_opens = stats.get("unique_opens", 0)
    unique_clicks = stats.get("unique_clicks", 0)
    bounces = stats.get("bounces", 0)

    open_rate = (unique_opens / delivered * 100) if delivered > 0 else 0
    click_rate = (unique_clicks / delivered * 100) if delivered > 0 else 0

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("配信数", delivered)
    c2.metric("開封率", f"{open_rate:.1f}%", f"{unique_opens} 件")
    c3.metric("クリック率", f"{click_rate:.1f}%", f"{unique_clicks} 件")
    c4.metric("バウンス数", bounces)

    st.divider()

    detail = {
        "項目": [
            "配信数",
            "開封数（ユニーク）",
            "総開封数",
            "クリック数（ユニーク）",
            "総クリック数",
            "バウンス数",
            "購読解除数",
        ],
        "件数": [
            stats.get("delivered", 0),
            stats.get("unique_opens", 0),
            stats.get("opens", 0),
            stats.get("unique_clicks", 0),
            stats.get("clicks", 0),
            stats.get("bounces", 0),
            stats.get("unsubscribes", 0),
        ],
    }
    st.dataframe(pd.DataFrame(detail), use_container_width=True, hide_index=True)

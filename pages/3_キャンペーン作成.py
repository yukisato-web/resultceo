import streamlit as st
import pandas as pd
import pytz
from datetime import datetime
from database import init_db, SessionLocal, Campaign, Template
from services.sheets_service import get_subscribers
from services.email_service import send_campaign

init_db()

JST = pytz.timezone("Asia/Tokyo")

st.set_page_config(page_title="キャンペーン作成", page_icon="🚀", layout="wide")
st.title("🚀 キャンペーン作成・送信")

STATUS_LABELS = {
    "draft": "下書き",
    "scheduled": "送信予定",
    "sending": "送信中",
    "sent": "送信済み",
    "failed": "失敗",
}

tab_new, tab_list = st.tabs(["新規キャンペーン", "キャンペーン一覧"])

# ---- 新規キャンペーンタブ ----
with tab_new:
    db = SessionLocal()
    try:
        templates = db.query(Template).order_by(Template.name).all()
    finally:
        db.close()

    if not templates:
        st.warning("⚠️ テンプレートがありません。先に「テンプレート管理」でテンプレートを作成してください。")
        st.stop()

    campaign_name = st.text_input("キャンペーン名 *", placeholder="例: 2025年1月ニュースレター")
    selected_template_name = st.selectbox("使用するテンプレート *", [t.name for t in templates])

    st.divider()
    send_option = st.radio("送信タイミング", ["今すぐ送信", "日時を指定して送信"], horizontal=True)

    scheduled_at_utc = None
    if send_option == "日時を指定して送信":
        col1, col2 = st.columns(2)
        with col1:
            send_date = st.date_input("送信日（日本時間）")
        with col2:
            send_time = st.time_input("送信時刻（日本時間）")
        scheduled_at_jst = JST.localize(datetime.combine(send_date, send_time))
        scheduled_at_utc = scheduled_at_jst.astimezone(pytz.utc).replace(tzinfo=None)
        st.caption(f"UTC換算: {scheduled_at_utc.strftime('%Y-%m-%d %H:%M')} UTC")

    st.divider()
    col_prev, col_send = st.columns([1, 3])

    with col_prev:
        preview = st.button("👁️ プレビュー")
    with col_send:
        send = st.button("📤 送信 / スケジュール登録", type="primary")

    # プレビュー
    if preview:
        db = SessionLocal()
        try:
            t = db.query(Template).filter(Template.name == selected_template_name).first()
            if t:
                st.subheader("プレビュー")
                st.markdown(f"**件名:** {t.subject}")
                st.components.v1.html(t.html_body, height=450, scrolling=True)
        finally:
            db.close()

    # 送信
    if send:
        if not campaign_name.strip():
            st.error("キャンペーン名を入力してください")
        else:
            db = SessionLocal()
            try:
                t = db.query(Template).filter(Template.name == selected_template_name).first()

                try:
                    subscribers = get_subscribers()
                except Exception as e:
                    st.error(f"配信リストの取得に失敗しました:\n\n{e}")
                    st.stop()

                if send_option == "今すぐ送信":
                    with st.spinner(f"{len(subscribers)} 件に送信中..."):
                        result = send_campaign(
                            recipients=subscribers,
                            subject=t.subject,
                            html_body=t.html_body,
                            campaign_name=campaign_name.strip(),
                        )

                    campaign = Campaign(
                        name=campaign_name.strip(),
                        template_id=t.id,
                        status="sent",
                        sent_at=datetime.utcnow(),
                        recipient_count=result["success_count"],
                        sendgrid_category=result["tag"],
                    )
                    db.add(campaign)
                    db.commit()

                    st.success(f"✅ {result['success_count']} 件に送信しました！")
                    if result["error_count"] > 0:
                        st.warning(f"⚠️ {result['error_count']} 件の送信に失敗しました")
                        with st.expander("失敗したメールアドレスを確認"):
                            st.json(result["errors"])

                else:
                    campaign = Campaign(
                        name=campaign_name.strip(),
                        template_id=t.id,
                        status="scheduled",
                        scheduled_at=scheduled_at_utc,
                    )
                    db.add(campaign)
                    db.commit()
                    jst_str = scheduled_at_jst.strftime("%Y-%m-%d %H:%M")
                    st.success(f"✅ {jst_str}（日本時間）に送信予定で登録しました！")

            except Exception as e:
                st.error(f"エラーが発生しました: {e}")
            finally:
                db.close()

# ---- キャンペーン一覧タブ ----
with tab_list:
    db = SessionLocal()
    try:
        campaigns = db.query(Campaign).order_by(Campaign.created_at.desc()).all()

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
            st.info("キャンペーンがまだありません。")
    finally:
        db.close()

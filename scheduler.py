import logging
import streamlit as st
from apscheduler.schedulers.background import BackgroundScheduler

logger = logging.getLogger(__name__)


def _check_and_send():
    """スケジュール済みキャンペーンを1分ごとに確認して送信する"""
    from datetime import datetime
    from database import SessionLocal, Campaign
    from services.sheets_service import get_subscribers
    from services.email_service import send_campaign

    db = SessionLocal()
    try:
        due = (
            db.query(Campaign)
            .filter(Campaign.status == "scheduled", Campaign.scheduled_at <= datetime.utcnow())
            .all()
        )

        for campaign in due:
            try:
                campaign.status = "sending"
                db.commit()

                if not campaign.template:
                    campaign.status = "failed"
                    db.commit()
                    continue

                subscribers = get_subscribers()
                result = send_campaign(
                    recipients=subscribers,
                    subject=campaign.template.subject,
                    html_body=campaign.template.html_body,
                    campaign_name=campaign.name,
                )

                campaign.status = "sent"
                campaign.sent_at = datetime.utcnow()
                campaign.recipient_count = result["success_count"]
                campaign.sendgrid_category = result["tag"]
                db.commit()
                logger.info("キャンペーン '%s' 送信完了: %d件", campaign.name, result["success_count"])

            except Exception as e:
                campaign.status = "failed"
                db.commit()
                logger.error("キャンペーン '%s' 送信失敗: %s", campaign.name, e)
    finally:
        db.close()


@st.cache_resource
def start_scheduler() -> BackgroundScheduler:
    """アプリ全体で1つだけ起動するバックグラウンドスケジューラー"""
    scheduler = BackgroundScheduler()
    scheduler.add_job(_check_and_send, trigger="interval", minutes=1, id="campaign_check")
    scheduler.start()
    logger.info("スケジューラー起動")
    return scheduler

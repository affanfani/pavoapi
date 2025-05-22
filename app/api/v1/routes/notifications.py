from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session

from app.schemas.notification import SlackNotificationDTO, EmailNotificationDTO
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope, session_scope_phoenix
from app.utils.slack import Slack
from app.services.notification import NotificationService


router = APIRouter()

@router.post("/slack")
def send_slack_notification(payload: SlackNotificationDTO):
    service = NotificationService()
    service.notify_slack(payload.entry_type, payload.name)
    return {"status": "Slack notification sent"}

@router.post("/email")
def send_email_notification(payload: EmailNotificationDTO):
    service = NotificationService()
    service.notify_email(payload.to, payload.subject, payload.body)
    return {"status": "Email sent"}

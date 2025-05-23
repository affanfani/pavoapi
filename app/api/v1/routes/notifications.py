from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.notification import SlackNotificationDTO, EmailNotificationDTO
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope
from app.services.notification import NotificationService


router = APIRouter()

@router.post("/slack")
def send_slack_notification(
    payload: SlackNotificationDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Endpoint to send a Slack notification.

    This endpoint receives a notification payload with an entry type and a name,
    then triggers the Slack notification service to send a formatted message
    to the configured Slack channel.

    Args:
        payload (SlackNotificationDTO): The payload containing the type of entry 
            (e.g., 'carrier' or 'wholesaler') and the associated name.
        db (Session, optional): Database session dependency, injected automatically.
        session_data (SimpleNamespace, optional): OAuth session data dependency, injected automatically.

    Returns:
        dict: A JSON response indicating the notification status.
    """
    service = NotificationService()
    service.notify_slack(payload.entry_type, payload.name)
    return {"status": "Slack notification sent"}

@router.post("/email")
def send_email_notification(
    payload: EmailNotificationDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Endpoint to trigger an email notification when a new carrier or wholesaler is added.
    
    This endpoint calls the NotificationService to send an email notification to the 
    Pavo team when a new entity is added to the system.

    Args:    
        payload : EmailNotificationDTO
            The request body containing the entry type ("carrier" or "wholesaler") and the name.
        db : Session
            SQLAlchemy database session, automatically injected.
        session_data : SimpleNamespace
            OAuth session data, injected by the authentication middleware.

    Returns:
        dict
            A simple status message confirming the email was sent.    
    """
    service = NotificationService()
    service.notify_email(payload.entry_type, payload.name)
    return {"status": "Email sent"}

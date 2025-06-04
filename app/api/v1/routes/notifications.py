from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.schemas.notification import SlackNotificationDTO, EmailNotificationDTO
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope
from app.services.notification import NotificationService
from app.core.log import logger


router = APIRouter()

@router.post("/slack", summary="Send Slack notification", tags=["notifications"])
async def send_slack_notification(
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
    logger.info("Received Slack notification payload", extra={"payload": payload.model_dump()})
     
    service = NotificationService()
    return await service.send_slack_notification(payload)

@router.post("/email", summary="Send Email notification", tags=["notifications"])
async def send_email_notification(
    payload: EmailNotificationDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Endpoint to send a Email notification.

    This endpoint receives a notification payload with an entry type and a name,
    then triggers the Email notification service to send a formatted message
    to the configured Email channel.

    Args:
        payload (EmailNotificationDTO): The payload containing the type of entry 
            (e.g., 'carrier' or 'wholesaler') and the associated name.
        db (Session, optional): Database session dependency, injected automatically.
        session_data (SimpleNamespace, optional): OAuth session data dependency, injected automatically.

    Returns:
        dict: A JSON response indicating the notification status.
    """
    logger.info("Received Email notification payload", extra={"payload": payload.model_dump()})
     
    service = NotificationService()
    return await service.send_email_notification(payload)
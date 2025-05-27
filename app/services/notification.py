from types import SimpleNamespace
import os

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.repository.notification import NotificationRepository
from app.utils.exceptions import ExistsException, BadRequestException
from app.schemas.notification import SlackNotificationDTO, EmailNotificationDTO
from app.utils.pavo_api import PavoAPI


class NotificationService:
    """
    Service class responsible for sending notifications via Slack and Email.
    """    
    
    def __init__(self):
        """
        Initializes the NotificationService with Slack and Email utilities.
        """
        self.pavo_api = PavoAPI()
        self.repository = NotificationRepository(self.pavo_api)

    async def send_slack_notification(self, request: SlackNotificationDTO):
        """
        Sends a Slack notification message based on the entry type and name.

        Args:
            entry_type (str): The type of entry triggering the notification (e.g., 'carrier', 'wholesaler').
            name (str): The name associated with the entry.

        Raises:
            ValueError: If the entry_type is invalid or not recognized.
            InternalException: If the notification could not be sent due to an internal error.
        """
        payload = request
        
        return self.repository.send_slack_notification(payload)      
    
    async def send_email_notification(self, request: EmailNotificationDTO):
        """
        Sends a Email notification message based on the entry type and name.

        Args:
            entry_type (str): The type of entry triggering the notification (e.g., 'carrier', 'wholesaler').
            name (str): The name associated with the entry.

        Raises:
            ValueError: If the entry_type is invalid or not recognized.
            InternalException: If the notification could not be sent due to an internal error.
        """
        payload = request
        
        return self.repository.send_email_notification(payload)   
    
    
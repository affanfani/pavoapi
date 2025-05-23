from types import SimpleNamespace
import os

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.auth import AuthService
from app.utils.exceptions import InternalException
from app.utils.slack import Slack
from app.utils.email import EmailQueue
from app.constants.constants import (
    SLACK_MESSAGES, 
    SLACK_CHANNEL_NEW_ENTRIES, 
    EMAIL_PAVO, 
    EMAIL_PAVO_SUBJECT, 
    EMAIL_MESSAGES
)

class NotificationService:
    """
    Service class responsible for sending notifications via Slack and Email.
    """
    
    
    def __init__(self):
        """
        Initializes the NotificationService with Slack and Email utilities.
        """
        self.slack = Slack()
        self.email = EmailQueue()

    def notify_slack(self, entry_type: str, name: str):
        """
        Sends a Slack notification message based on the entry type and name.

        Args:
            entry_type (str): The type of entry triggering the notification (e.g., 'carrier', 'wholesaler').
            name (str): The name associated with the entry.

        Raises:
            ValueError: If the entry_type is invalid or not recognized.
            InternalException: If the notification could not be sent due to an internal error.
        """
        try:
            message_template = SLACK_MESSAGES.get(entry_type)
            if not message_template:
                raise ValueError(f"Invalid entry type '{entry_type}'")

            message = message_template.format(name=name)
            self.slack.send_message(message, SLACK_CHANNEL_NEW_ENTRIES)
            
        except Exception as e:
            raise InternalException("The notification could not be sent via Slack.") from e        

    def notify_email(self, entry_type: str, name: str):
        """
        Sends an email notification to the Pavo team when a new carrier or wholesaler is added.

        Args:
            entry_type : str
                The type of entry being added. Must be either "carrier" or "wholesaler".
            name : str
                The name of the newly added carrier or wholesaler.

        Raises:
            ValueError:
                If the provided entry_type is not valid.
            InternalException:
                If any error occurs while preparing or sending the email.

        Behavior:
            This method retrieves the appropriate email body template from EMAIL_MESSAGES based on the 
            entry type, formats it with the provided name, and sends the email to the Pavo team 
            (hello@pavoinsure.com) via the EmailQueue service. If an invalid entry_type is passed or 
            the email fails to send, an InternalException is raised.
        """
        try:
            recipient = recipient = "lsabogalarias@gmail.com" if os.environ.get("ENV") == "LOCAL" else EMAIL_PAVO
            subject = EMAIL_PAVO_SUBJECT
            html_template  = EMAIL_MESSAGES.get(entry_type)
            
            if not html_template :
                raise ValueError(f"Invalid entry type '{entry_type}'")

            html_body = html_template .format(name=name)
            self.email.send_message(recipient=recipient, subject=subject, body=html_body)            

        except Exception as e:
            raise InternalException("The notification could not be sent via Email.") from e
    
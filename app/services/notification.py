from types import SimpleNamespace

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.auth import AuthService
from app.utils.exceptions import InternalException
from app.utils.slack import Slack
from app.utils.email import EmailQueue
from app.constants.constants import SLACK_MESSAGES, SLACK_CHANNEL_NEW_ENTRIES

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

    def notify_email(self, to_email: str, subject: str, body: str):
        try:
            self.email.send_email(to_email, subject, body)
        except Exception as e:
            raise InternalException("The notification could not be sent via email") from e    
    
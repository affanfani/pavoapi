import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from typing import Any

from app.core.log import logger


class Slack:
    def __init__(self):
        slack_token = os.environ.get("SLACK_TOKEN")
        
        # Log the token status for debugging
        if not slack_token:
            logger.error("SLACK_TOKEN environment variable is not set")
        else:
            # Log token info without exposing the actual token
            logger.info("SLACK_TOKEN found in environment", extra={
                "token_length": len(slack_token),
                "token_prefix": slack_token[:10] + "..." if len(slack_token) > 10 else "REDACTED",
            })
        
        self.client = WebClient(token=slack_token)
        self.slack_channel_test = os.getenv("SLACK_CHANNEL_FOR_TESTING")
    
    def send_message(self, message: str, channel: str = "#partner-signins"):
        env = os.environ.get("ENV", "").lower()
        if env in ("local", "dev"):
            channel=self.slack_channel_test
        
        try:
            response = self.client.chat_postMessage(
                channel=channel,
                text=message
            )
            
            logger.info("Slack message sent successfully", extra={
                "slack_ts": response['ts'],
                "channel_name": channel,
                "log_message": message,
                "slack_token": os.environ.get("SLACK_TOKEN"),
                "env": os.environ.get("ENV")
            })
        except SlackApiError as e:
            logger.error(
                "Slack message sending failed", extra={
                "error": e.response['error'],
                "channel_name": channel,
                "log_message": message,
                "slack_token": os.environ.get("SLACK_TOKEN"),
                "env": os.environ.get("ENV")    
            })

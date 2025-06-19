import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from typing import Any

from . import params
from app.core.log import logger


class Slack:
    def __init__(self):
        self.client = WebClient(token=os.environ.get("SLACK_TOKEN"))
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
            print(f"Message sent: {response['ts']}")
            logger.info("Message sent successfully", extra={
                "timestamp": response['ts'],
                "channel": channel,
                "message": message
            })
        except SlackApiError as e:
            logger.error(
                "Error sending message in Portal-api", extra={
                "error": e.response['error'],
                "channel": channel,
                "message": message
            })
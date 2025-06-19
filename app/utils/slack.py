import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from typing import Any

from . import params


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
        except SlackApiError as e:
            print(f"Error sending message: {e.response['error']}")
            
import os
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from typing import Any

from . import params

class Slack:
    def __init__(self):
        self.client = WebClient(token=os.environ.get("SLACK_TOKEN"))
    
    def send_message(self, message: str, channel: str = "#partner-signins"):
        try:
            response = self.client.chat_postMessage(
                channel=channel,
                text=message
            )
            print(f"Message sent: {response['ts']}")
        except SlackApiError as e:
            print(f"Error sending message: {e.response['error']}")
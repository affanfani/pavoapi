import json
import os
import boto3
from aws_lambda_powertools.logging import Logger

logger = Logger(level=os.environ.get("LOG_LEVEL", "INFO"))


class EmailQueue:
    def __init__(self):
        self.queue_url = os.environ.get("AWS_SQS_URL")
        self.client = boto3.client('sqs', region_name=os.environ.get("AWS_REGION"))

    def send_message(self, recipient, subject, body):
        try:
            message = {
                'recipient': recipient,
                'subject': subject,
                'body': body
            }
            # Convert the message to a JSON string
            message_body = json.dumps(message)
            
            # Send the message to the SQS queue
            response = self.client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=message_body
            )

            return response

        except Exception as e:
            logger.error("An error occurred: %s", e)
            return None
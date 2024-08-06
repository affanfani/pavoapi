import json
import os
import boto3
from aws_lambda_powertools.logging import Logger
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders

logger = Logger(level=os.environ.get("LOG_LEVEL", "INFO"))


class EmailQueue:
    def __init__(self):
        self.queue_url = os.environ.get("AWS_SQS_URL")
        environment = os.environ.get("ENV")
        if not self.queue_url:
            region = os.environ.get("AWS_REGION", "us-east-1")
            account_id = os.environ.get("AWS_ACCOUNT_ID")
            sqs_queue_name = os.environ.get("SQS_QUEUE_NAME")
            self.queue_url = f"https://sqs.{region}.amazonaws.com/{account_id}/{sqs_queue_name}"
        print(f"SQS_QUEUE_URL for {environment} env - {self.queue_url}")

        self.client = boto3.client('sqs', region_name=os.environ.get("AWS_REGION"))

    def send_message(self, recipient, subject, body, attachment_path = None):
        try:
            msg = MIMEMultipart()
            msg['From'] = "noreply@pavoinsure.com"
            msg['To'] = recipient
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))

            filename = attachment_path.split("/")[-1]
            attachment = open(attachment_path, "rb")

            p = MIMEBase('application', 'octet-stream')
            p.set_payload((attachment).read())
            encoders.encode_base64(p)
            p.add_header('Content-Disposition', f"attachment; filename= {filename}")
            msg.attach(p)

            message_body = msg.as_string()
            logger.info(f"Message to be sent to SQS queue: {message_body}")
            
            #message = {
            #    'sender_email': "noreply@pavoinsure.com",
            #    'recipient_email': recipient,
            #    'subject': subject,
            #    'body_text': body
            #}
            # Convert the message to a JSON string
            #message_body = json.dumps(message)
            
            
            # Send the message to the SQS queue
            response = self.client.send_message(
                QueueUrl=self.queue_url,
                MessageBody=message_body
            )

            logger.info(f"Message sent to SQS URL {self.queue_url} queue with message id: {response['MessageId']}")

            return response

        except Exception as e:
            logger.error("An error occurred: %s", e)
            return None

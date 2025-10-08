import uuid, json, boto3
from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.repository.signed_agreement_file_analysis_repository import SignedAgreementFileAnalysisRepository
from app.models.signed_agreement_file_analysis import AnalysisStatus
from app.core.log import logger


TEMP_BUCKET = "pavo-textract-test"
SQS_QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789/pavo-textract-sqs-test"

s3_client = boto3.client("s3", region_name="us-east-1")
sqs_client = boto3.client("sqs", region_name="us-east-1")


class SignedAgreementFileAnalysisService:
    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()
        self.repo = SignedAgreementFileAnalysisRepository(self.api)

    def upload_file(self, application_id: str, file) -> str:
        logger.info(
           "Service: upload_file",
           extra={"application_id": application_id}
        )
        file_uuid = str(uuid.uuid4())
        s3_key = f"temp/{file_uuid}/{file.filename}"

        # Save in DB
        self.repo.create(file_uuid, s3_key, application_id)

        # Upload to S3
        s3_client.upload_fileobj(file.file, TEMP_BUCKET, s3_key)

        # Send message to SQS
        message = {"uuid": file_uuid, "s3_key": s3_key, "application_id": application_id}
        sqs_client.send_message(QueueUrl=SQS_QUEUE_URL, MessageBody=json.dumps(message))

        return file_uuid

    def get_status(self, uuid: str):
        logger.info(
           "Service: get_status",
           extra={"uuid": uuid}
        )
        
        record = self.repo.get_by_uuid(uuid)
        if not record:
            return None
        return {"status": record.status.value, "result": record.result}
    
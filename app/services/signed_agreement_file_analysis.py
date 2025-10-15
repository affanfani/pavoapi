import uuid, json, boto3
from datetime import datetime, timezone
from sqlalchemy.orm import Session
from fastapi import File, UploadFile
from io import BytesIO
from ksuid import KsuidMs
from app.repository.signed_agreement_file_analysis_repository import SignedAgreementFileAnalysisRepository
from app.models.signed_agreement_file_analysis import AnalysisStatus
from app.utils.pavo_api import PavoAPI
from app.utils.aws import upload_to_temp_bucket
from app.utils.validate_file import validate_upload_file
from app.constants import constants
from app.core.log import logger


sqs_client = boto3.client("sqs", region_name="us-east-1")


class SignedAgreementFileAnalysisService:
    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()
        self.repo = SignedAgreementFileAnalysisRepository(self.db, self.api)

        
    async def upload_file(self, application_uid: str, provider:str, file) -> str:
        logger.info(
           "Service: upload_file",
           extra={
               "application_id": application_uid,
               "provider": provider
            }
        )

        # Validate file type and size
        await validate_upload_file(
            file,
            constants.MAX_UPLOAD_FILE_SIZE_MB,
            constants.ALLOWED_MIME_TYPES
        )

        file_uuid = str(uuid.uuid4())
        
        upload_result = await upload_to_temp_bucket(file_uuid, file)
        s3_key = upload_result["fileName"]
                
        # Save record to DB
        self.repo.create(file_uuid, s3_key, application_uid)

        # Send message to SQS
        message = {
            "uuid": file_uuid,
            "s3_key": s3_key,
            "application_uid": application_uid,
            "provider": provider,
            "s3_bucket": constants.TEMP_BUCKET_NAME
        }
                
        try:
            response = sqs_client.send_message(
                QueueUrl= constants.SQS_QUEUE_URL,
                MessageBody=json.dumps(message)
            )
            logger.info(f"SQS message sent successfully for {file_uuid}")
        except Exception as e:
            logger.error(f"Error sending SQS message: {str(e)}")
            raise

        return {
            "file_uuid": file_uuid, 
            "response": response
        }

    def get_status(self, uuid: str):
        logger.info(
           "Service: get_status",
           extra={"uuid": uuid}
        )
        
        record = self.repo.get_by_uuid(uuid)
        if not record:
            return None
        return {"status": record.status, "result": record.result}
    
import os
from types import SimpleNamespace
import boto3, uuid, json
from fastapi import APIRouter, UploadFile, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.signed_agreement_file_analysis import SignedAgreementFileAnalysisService

from app.models.signed_agreement_file_analysis import SignedAgreementFileAnalysis
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope, session_scope_phoenix
from app.utils.aws import upload_file


router = APIRouter()

TEMP_BUCKET = "pavo-textract-test"
SQS_QUEUE_URL = "https://sqs.us-east-1.amazonaws.com/123456789/pavo-textract-sqs-test"

s3_client = boto3.client("s3", region_name="us-east-1")
sqs_client = boto3.client("sqs", region_name="us-east-1")

@router.post("/files/upload")
async def upload_file(
    application_id: str, 
    file: UploadFile, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    service = SignedAgreementFileAnalysisService(db)
    try:
        file_uuid = service.upload_file(application_id, file)
        return {"uuid": file_uuid, "message": "File uploaded and queued for analysis"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
    
@router.get("/files/status/{uuid}")
def get_file_status(
    uuid: str, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    service = SignedAgreementFileAnalysisService(db)
    status = service.get_status(uuid)
    if not status:
        raise HTTPException(status_code=404, detail="File not found")
    return status


from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware
from app.core.log import logger
from app.services.file import FileService
from app.services.application import ApplicationService
from app.db.database import session_scope
from sqlalchemy.orm import Session

router = APIRouter()

@router.post("")
async def upload_file(
    file: UploadFile = File(...),
    application_uid: str = Form(None),  # Make it optional
    file_type: str = Form(None),  # Make it optional
    db: Session = Depends(session_scope),
#    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    logger.info(f"Uploading file {file.filename} for application {application_uid}")
    
    # If this is an application file (has application_uid), use ApplicationService
    if application_uid and file_type:
        application_service = ApplicationService(db)
        return await application_service.submit_application_file(application_uid, file_type, file)
    
    # Otherwise use regular FileService
    file_service = FileService()
    response = await file_service.upload_file(file)
    return response

@router.get("/{file_name}")
async def get_file(
    file_name = str,
#    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    logger.info(f"Getting file {file_name}")
    file_service = FileService()
    response = await file_service.get_file(file_name)
    return response
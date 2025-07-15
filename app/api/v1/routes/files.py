from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session
from app.db.database import session_scope

from app.services.file import FileService
from app.services.application import ApplicationService

router = APIRouter()

@router.post("")
async def upload_file(
    file: UploadFile = File(...),
#    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    print("Uploading file...")
    fileService = FileService()
    
    response = await fileService.upload_file(file)
    
    return response

@router.get("/{file_name}")
async def get_file(
    file_name = str,
#    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    print("Getting file...")
    fileService = FileService()
    
    response = await fileService.get_file(file_name)
    
    return response

@router.get("/applications/{application_uid}/files")
async def get_application_files(
    application_uid: str,
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return application_service.get_application_files(application_uid)

@router.get("/applications/{application_uid}/files/{file_id}/presigned-url")
async def get_file_presigned_url(
    application_uid: str,
    file_id: int,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Generate a presigned URL for viewing a specific file.
    This endpoint proxies the request to phoenix to get a presigned URL.
    """
    application_service = ApplicationService(db)
    return await application_service.get_file_presigned_url(application_uid, file_id)
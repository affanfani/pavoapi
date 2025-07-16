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

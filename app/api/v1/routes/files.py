from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware

from app.services.file import FileService


router = APIRouter()

@router.post("")
async def upload_file(
    file: UploadFile = File(...),
    entity_type: str = Form(None),
    entity_id: str = Form(None),
    file_type: str = Form(None),
#    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    print("Uploading file...")
    fileService = FileService()
    
    response = await fileService.upload_file(file, entity_type, entity_id, file_type)
    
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

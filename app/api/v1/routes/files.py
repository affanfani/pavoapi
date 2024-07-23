from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware

from app.services.file import FileService

router = APIRouter()

@router.post("/")
async def upload_file(
    file: UploadFile = File(...),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    print("Uploading file...")
    fileService = FileService()
    
    response = await fileService.upload_file(file)
    
    return response
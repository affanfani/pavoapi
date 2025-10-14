from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, Form, File
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application_file import AdminReplaceFileRequestDTO, AdminUpdateApplicationFileRequestDTO
from app.core.middleware.oauth import oauth_middleware

from app.services.admin.application_file_service import ApplicationFileService
from app.repository.application_file_repository import ApplicationFileRepository

from app.utils.pavo_api import PavoAPI
from app.constants import constants


router = APIRouter()


repository = ApplicationFileRepository(pavo_api=PavoAPI())
service = ApplicationFileService(repository=repository)


@router.post("/replace-file")
async def replace_file(
    file: UploadFile = File(...), 
    file_id: Optional[str] = Form(None),
    application_uid: str = Form(...),
    file_category: str = Form(...),
    filename: str = Form(...),
    content_type: str = Form(...),
    original_url: str = Form(...),
):      
    file_id_int = int(file_id) if file_id and file_id.isdigit() else None
    
    if isinstance(file_category, str) and file_category in (constants.TYPE_PFA_FILE, constants.TYPE_SIGNED_PFA_FILE, constants.TYPE_SIGNED_PFA_2_FILE):
        return service.replace_pfa_file(file, application_uid, original_url)
    else:        
        return service.replace_and_update_file(
            file=file,
            file_id=file_id_int,
            application_uid=application_uid,
            file_category=file_category,
            filename=filename,
            content_type=content_type,
        )    


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.delete_application_file(file_id)
    return response
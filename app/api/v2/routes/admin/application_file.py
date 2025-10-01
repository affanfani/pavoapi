from fastapi import APIRouter, Depends, UploadFile, Form, File
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application_file import AdminReplaceFileRequestDTO, AdminUpdateApplicationFileRequestDTO
from app.core.middleware.oauth import oauth_middleware

from app.services.admin.application_file_service import ApplicationFileService
from app.repository.application_file_repository import ApplicationFileRepository

from app.utils.pavo_api import PavoAPI


router = APIRouter()


repository = ApplicationFileRepository(pavo_api=PavoAPI())
service = ApplicationFileService(repository=repository)


@router.post("/generate-presigned-replace")
async def generate_presigned_replace(    
    payload: AdminReplaceFileRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.generate_presigned_replace(payload)
    return response


@router.post("/replace-file")
async def replace_file(
    file: UploadFile = File(...), 
    file_id: str = Form(...),
    application_uid: str = Form(...),
    file_category: str = Form(...),
    filename: str = Form(...),
    content_type: str = Form(...),
):    
    return service.replace_and_update_file(
        file=file,
        file_id=file_id,
        application_uid=application_uid,
        file_category=file_category,
        filename=filename,
        content_type=content_type
    )    


@router.put("/replace-file-pfa/applicationUid/{application_uid}")
async def replace_file_pfa(
    application_uid: str,
    name: str = Form(...),
    newfile: UploadFile = File(...),
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.update_replace_file_pfa(application_uid, name, newfile)
    return response


@router.delete("/{file_id}")
async def delete_file(
    file_id: int,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.delete_application_file(file_id)
    return response
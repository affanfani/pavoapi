from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application_file import AdminUpdateApplicationFileRequestDTO
from app.core.middleware.oauth import oauth_middleware

from app.services.admin.application_file_service import ApplicationFileService
from app.repository.application_file_repository import ApplicationFileRepository

from app.utils.pavo_api import PavoAPI


router = APIRouter(prefix="/application-files", tags=["application-files"])


repository = ApplicationFileRepository(pavo_api=PavoAPI())
service = ApplicationFileService(repository=repository)

@router.patch("/files/{file_id}")
async def update_file(
    file_id: int,
    request: AdminUpdateApplicationFileRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.update_application_file(file_id, request)
    return response


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: int,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    response = service.delete_application_file(file_id)
    return response
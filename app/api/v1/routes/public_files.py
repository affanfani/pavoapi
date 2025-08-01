from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope


from types import SimpleNamespace
from app.services.application import ApplicationService

router = APIRouter()

@router.get("/applications/{application_uid}/files")
async def get_application_files(
    application_uid: str,
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return application_service.get_application_files(application_uid)

@router.get("/applications/{application_uid}/files/{file_id}/presigned-url")
async def get_public_file_presigned_url(
    application_uid: str,
    file_id: int,
    db: Session = Depends(session_scope)
):
    """
    Generate a presigned URL for viewing a specific file.
    This endpoint proxies the request to phoenix to get a presigned URL.
    """
    application_service = ApplicationService(db)
    return await application_service.get_public_file_presigned_url(application_uid, file_id)

__all__ = ["router"]
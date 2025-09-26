from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application import ApplicationDTORefreshQuote
from app.core.middleware.oauth import oauth_middleware
from app.core.log import logger

from app.services.admin.application_file_service import ApplicationFileService
from app.repository.application_file_repository import ApplicationFileRepository

from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN



router = APIRouter()

repository = ApplicationFileRepository(pavo_api=PavoAPI())
service = ApplicationFileService(repository=repository)

@router.delete("/files/{file_id}")
async def delete_file(
    file_id: int,
    db: Session = Depends(session_scope)
):
    response = service.delete_file(file_id)
    return response
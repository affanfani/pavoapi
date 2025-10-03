from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application import ApplicationDTORefreshQuote
from app.core.middleware.oauth import oauth_middleware
from app.core.log import logger

from app.services.admin.application_service import ApplicationAdminService
from app.repository.application_repository import ApplicationRepository

from app.utils.pavo_api import PavoAPI



router = APIRouter()

repository = ApplicationRepository(pavo_api=PavoAPI())
service = ApplicationAdminService(repository=repository)

@router.get("/{application_uid}")
async def get_s3_uploads_by_applicationuid(
    application_uid: str, 
):
    """
    Refresh the application quote.
    This endpoint allows an admin to refresh the quote for a specific application.
    It requires the application_uid.
    The session data is used to validate the user's roles.
    """


    response =  service.get_s3_uploads_by_applicationuid(
        application_uid=application_uid
    )

    return response 

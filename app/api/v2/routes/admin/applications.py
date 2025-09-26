from fastapi import APIRouter, Depends, Body

from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace

from app.schemas.application import ApplicationDTORefreshQuote, ApplicationRequestDTO
from app.core.middleware.oauth import oauth_middleware
from app.core.log import logger

from app.services.admin.application_service import ApplicationAdminService
from app.repository.application_repository import ApplicationRepository

from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN



router = APIRouter()

repository = ApplicationRepository(pavo_api=PavoAPI())
service = ApplicationAdminService(repository=repository)

@router.post("/{quote_uid}/refresh-quote")
async def refrest_application_quote(
    quote_uid: str,
    quote_info: ApplicationDTORefreshQuote,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Refresh the application quote.
    This endpoint allows an admin to refresh the quote for a specific application.
    It requires the quote_uid.
    The session data is used to validate the user's roles.
    """

    logger.info(
        "Refreshing quote",
        extra={"email": session_data.email, "quote_uid": quote_uid, "quote_info": quote_info}
    )

    validate_roles(session_data)

    response =  service.refrest_application_quote(
        quote_uid=quote_uid,
        quote_info=quote_info
    )

    return response 



@router.post("/requote")
@router.post("/requote/")
async def update_application_for_create_new_quote(
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    logger.info(
        "Requoting application",
        extra={"email": session_data.email, "application": application}
    )
    validate_roles(session_data)
    
    return  service.create_new_application_for_requote(application)



def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        logger.warning(
            "Unauthorized access attempt",
            extra={"email": session_data.email, "roles": roles}
        )
        raise UnauthorizedException(detail="Access denied. Admins only.")

@router.put("/{application_uid}")
async def update_application(
    application_uid: str,
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):    
    response = service.update_application(application_uid=application_uid, application=application)
    return response


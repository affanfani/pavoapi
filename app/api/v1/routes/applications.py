from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body
from app.core.middleware.oauth import oauth_middleware

from app.schemas.application import ApplicationRequestDTO, SendQuotesData
from app.services.application import ApplicationService

router = APIRouter()

@router.post("/")
async def create_application(
    application: ApplicationRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    response = applicationService.create(application, session_data)

    return response

@router.put("/{application_uid}/")
async def update_application(
    application_uid: str,
    application: ApplicationRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.update(application_uid, application)

@router.get("/{application_uid}/")
async def get_application(
    application_uid: str,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.get_application(application_uid)

@router.post("/{application_uid}/quotes/send")
async def send_quotes(
    application_uid: str,
    data: SendQuotesData = Body(...),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.send_quotes(application_uid, data.email)

@router.post("/quote/{quote_uid}/accept")
async def accept_quote(
    quote_uid: str,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.accept_quote(quote_uid)

@router.get("/")
async def list_applications(
    agency_uid: str, 
    offset: int = 0,
    search: str = "",
    status: str = "",
    provider: str = "",
    limit: int = 100,
    count: bool = False,
    

    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.list_applications(agency_uid, offset, limit, count, search, status, provider, session_data)

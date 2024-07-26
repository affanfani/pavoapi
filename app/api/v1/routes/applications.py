from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope

from app.schemas.application import ApplicationRequestDTO, SendQuotesData
from app.services.application import ApplicationService

router = APIRouter()

@router.post("/")
async def create_application(
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    response = applicationService.create(application, session_data)

    return response

@router.put("/{application_uid}/")
async def update_application(
    application_uid: str,
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.update(application_uid, application)

@router.get("/{application_uid}/")
async def get_application(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.get_application(application_uid)

@router.post("/{application_uid}/quotes/send")
async def send_quotes(
    application_uid: str,
    data: SendQuotesData = Body(...),
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.send_quotes(application_uid, data.email)

@router.post("/{application_uid}/sendlink")
async def send_link(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return JSONResponse(status_code=200, content={"message": "Link sent successfully"})

@router.post("/quote/{quote_uid}/accept")
async def accept_quote(
    quote_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.accept_quote(quote_uid, session_data)

@router.get("/")
async def list_applications(
    agency_uid: str, 
    offset: int = 0,
    search: str = "",
    status: str = "",
    provider: str = "",
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.list_applications(agency_uid, offset, limit, count, search, status, provider, session_data)

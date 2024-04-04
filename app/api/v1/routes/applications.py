from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware

from app.schemas.application import ApplicationRequestDTO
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

@router.patch("/{application_uid}/")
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

@router.get("/")
async def list_applications(agency_uid: str, skip: int = 0, limit: int = 10):
    applicationService = ApplicationService()

    return applicationService.list_applications(agency_uid, skip, limit)

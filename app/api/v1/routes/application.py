from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware

from app.schemas.application import ApplicationRequestDTO, ApplicationResponseDTO
from app.services.application import ApplicationService

router = APIRouter()

@router.post("/")
async def create_application(
    application: ApplicationRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    return applicationService.create(application)
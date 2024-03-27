from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware

from app.schemas.agency import AgencyRequestDTO, AgencyResponseDTO
from app.services.agency import AgencyService

router = APIRouter()

@router.post("/")
async def create_agency(
    agency: AgencyRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()

    return agencyService.create(agency)
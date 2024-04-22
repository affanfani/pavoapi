from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware

from app.schemas.agency import AgencyDataDTO, InviteRequestDTO, UserUpdateRequestDTO
from app.services.agency import AgencyService

router = APIRouter()

@router.post("/")
async def create_agency(
    agencyData: str = Form(...),  
    eoFile: UploadFile = File(...),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agency_data = json.loads(agencyData)
    agency_data_parsed = AgencyDataDTO(**agency_data)

    agencyService = AgencyService()
    
    response = await agencyService.create(agency_data_parsed, eoFile)
    
    return response

@router.post("/users")
async def create_user(
    invites: InviteRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()
    agencyService.create_user(invites)

    return Response(status_code=200)

@router.get("/{agency_uid}/users")
async def get_users(
    agency_uid: str,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()
    response = agencyService.get_users(agency_uid)

    return response

@router.patch("/users")
async def patch_user(
    data: UserUpdateRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()
    response = agencyService.update_user(data)

    return response
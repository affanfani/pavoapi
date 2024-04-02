from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Request
from app.core.middleware.oauth import oauth_middleware

from app.schemas.agency import AgencyDataDTO
from app.services.agency import AgencyService
from app.utils.aws import upload_to_s3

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

    response = await agencyService.create(agency_data_parsed)

    if not hasattr(response, 'status_code'):
        await upload_to_s3(eoFile, response.agencyUID, "eo")
    
    return response

@router.post("/signature")
async def create_signature_link(
    agencyData: AgencyDataDTO,  
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()

    response = await agencyService.signature(agencyData)
    
    return response
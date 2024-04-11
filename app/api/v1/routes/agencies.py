from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from app.core.middleware.oauth import oauth_middleware

from app.schemas.agency import AgencyDataDTO, InviteRequestDTO
from app.services.agency import AgencyService
from app.utils.aws import upload_to_s3, get_file_size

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
    print(get_file_size(eoFile))
    await eoFile.seek(0)
    
    file_content = await eoFile.read()
    print(f"Size of file content to upload: {len(file_content)} bytes")
    if not file_content:
        raise ValueError("No data read from eoFile")
    
    await eoFile.seek(0)

    response = await agencyService.create(agency_data_parsed, eoFile)
    
    return response

@router.post("/invite")
async def invite(
    invites: InviteRequestDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService()
    agencyService.invite(invites)

    return Response(status_code=200)
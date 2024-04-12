import base64
from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, HTTPException, Request, UploadFile, File, Response
from fastapi.responses import JSONResponse
from app.core.middleware.oauth import oauth_middleware

from app.schemas.agency import AgencyDataDTO, InviteRequestDTO
from app.services.agency import AgencyService
from app.utils.aws import upload_to_s3, get_file_size

router = APIRouter()

@router.post("/")
async def create_agency(
    request: Request,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    form = await request.form()
    text_field = form.get("agencyData")  # Replace 'text_field_name' with your actual field name
    file = form.get("eoFile")  # Replace 'file_field_name' with your actual file field name

    if not text_field or not file:
        raise HTTPException(status_code=400, detail="Missing text field or file")

    # Assuming the text field contains JSON data that you want to parse
    try:
        text_data = json.loads(text_field)
        agency_data_parsed = AgencyDataDTO(**text_data)
        agency_uid = "agcy_2epFymNRZXeEEcO8rMZrxcqYnbI"
        print(text_data)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON in the text field")

    # To read file content
    file_content = await file.read()
    print(f"Filename: {file.filename}, File Size: {len(file_content)} bytes")

    response = await upload_to_s3(file_content, agency_uid, "eo")

    return Response(status_code=200)
    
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

@router.post("/{agency_uid}/upload/eo")
async def upload_eo(
    request: Request, agency_uid: str,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    file_name = request.headers.get("file-name")
    file_content = await request.body()
    file_encoded = base64.b64decode(file_content)

    if not file_content:
        return JSONResponse(status_code=400, content={"message": "No file data received"})
    
    print(f"Size of file content to upload: {len(file_content)} bytes")
    
    response = await upload_to_s3(file_encoded, file_name, agency_uid, "eo")
    
    return response
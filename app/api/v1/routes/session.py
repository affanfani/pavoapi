from types import SimpleNamespace
import os

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.airtable import AirTable

router = APIRouter()

@router.post("/check")
async def check_session(
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    airTable = AirTable(os.environ.get("AIRTABLE_ACCESS_TOKEN"), os.environ.get("AIRTABLE_BASE_ID"), "Agents")
    record = airTable.search_record({"Email": session_data.email})

    user = UserResponseDTO(
        email=session_data.email,
    )

    if record:
        if hasattr(record["fields"], "Approval"):
            isApproved = True
        else:
            isApproved = False

        isAdmin = True if record["fields"]["Type"] == "Admin" else False
        accountExists = True
        user.agencyUID = record["fields"]["UID"]
        user.name = record["fields"]["Name"]
    else:
        isApproved = False
        isAdmin = False
        accountExists = False
    
    return SessionResponseDTO(
        is_approved=isApproved,
        is_admin=isAdmin,
        account_exists=accountExists,
        user=user,
    )
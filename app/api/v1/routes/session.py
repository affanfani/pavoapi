from types import SimpleNamespace
import os

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session

from app.models.users import User
from app.models.signatures import Signature

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.airtable import AirTable

from app.db.database import session_scope

router = APIRouter()

@router.post("/check")
async def check_session(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):  
    user = db.query(User).filter(User.email == session_data.email).first()
    print(user)

    signature_file = ""
    if user:
        signature = db.query(Signature).filter(Signature.email == session_data.email).first()
        if signature:
            signature_file = signature.signature_file
    
    airTable = AirTable("Agents")
    record = airTable.search_record({"Email": session_data.email})

    print(record)

    user = UserResponseDTO(
        email=session_data.email,
    )

    if record:
        if "Approval" in record["fields"]:
            isApproved = True
        else:
            isApproved = False

        isAdmin = True if record["fields"]["Type"] == "Admin" else False
        accountExists = True
        user.agencyUID = record["fields"]["UID"]
        user.name = record["fields"]["Name"]
        user.signatureFile = signature_file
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
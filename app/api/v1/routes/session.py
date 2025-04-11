import json
from types import SimpleNamespace
import os

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session, aliased, contains_eager, joinedload, subqueryload, sessionmaker
from sqlalchemy import text, create_engine
from app.models.agency_users import AgencyUser
from app.models.user_roles import UserRole
from app.models.users import User
from app.models.signatures import Signature

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.airtable import AirTable
from app.utils.roles import (ADMIN, AGENCY_ADMIN,AGENCY_MEMBER,INSURED)

from app.db.database import session_scope

router = APIRouter()

ADMIN = ADMIN
AGENCY_ADMIN = AGENCY_ADMIN
AGENCY_MEMBER = AGENCY_MEMBER
INSURED= INSURED

def get_phoenix_session():
    db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    return Session()

@router.post("/check")
async def check_session(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):  
    user = (
        db.query(User)
        .filter(User.email == session_data.email)
        .options(
            joinedload(User.agency_users).joinedload(AgencyUser.agency),
            joinedload(User.role_users).joinedload(UserRole.role),
            joinedload(User.signatures)
        )
        .first()
    )

    signature_file = ""
    # in case of agent session the application_uid will be  ""
    application_uid = ""

    if user:
        signature = db.query(Signature).filter(Signature.email == session_data.email).first()
        if signature:
            signature_file = signature.signature_file
    
    # find the application_uid for the insured
    phoenix_session = get_phoenix_session()
    try:
    #     app_match = phoenix_session.execute(
    #         text("SELECT * FROM phoenix.applications WHERE insured_signature_email = :email"),
    #         {"email": session_data.email}
    #     ).fetchone()
        app_match = phoenix_session.execute(text("""
            SELECT a.application_uid
            FROM phoenix.contacts c
            JOIN phoenix.insureds i ON c.contact_uid = i.contact_uid
            JOIN phoenix.applications a ON i.insured_uid = a.insured_uid
            WHERE c.email = :email
        """), {"email": session_data.email}).fetchone()


        if app_match:
            application_uid = app_match[0]
    finally:
        phoenix_session.close()

    userDTO = UserResponseDTO(
        email=session_data.email,
        applicationUid=application_uid
    )


    if user:
        userDTO.userId = user.id
        
        isApproved = False
        for agency_user in user.agency_users:
            agency = agency_user.agency
            isApproved = agency.approved
            userDTO.agencyUid = agency.agency_uid

        print(user.role_users)
        
        isAdmin = False
        isInsured=False
        for role_user in user.role_users:
            print(role_user.role.id)
            if role_user.role.id == ADMIN:
                isAdmin = True
                break
            if role_user.role.id == AGENCY_ADMIN:
                isAdmin = True
                break
            if role_user.role.id == INSURED:
                isInsured = True
                break
        
        accountExists = True
        userDTO.name = user.name

        for signature in user.signatures:
            signature_file = signature.signature_file
        userDTO.signatureFile = signature_file
    else:
        isApproved = False
        isAdmin = False
        accountExists = False
        isInsured = False 
        
    
    return SessionResponseDTO(
        is_approved=isApproved,
        is_admin=isAdmin,
        account_exists=accountExists,
        is_insured=isInsured,
        user=userDTO,
    )
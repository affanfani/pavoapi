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
from app.utils.roles import (ADMIN, AGENCY_ADMIN,AGENCY_MEMBER,INSURED)

from app.db.database import session_scope, session_scope_phoenix

router = APIRouter()

ADMIN = ADMIN
AGENCY_ADMIN = AGENCY_ADMIN
AGENCY_MEMBER = AGENCY_MEMBER
INSURED= INSURED

@router.post("/check")
async def check_session(
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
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
    try:
        app_match = phoenix_db.execute(text("""
            SELECT a.application_uid
            FROM contacts c
            JOIN insureds i ON c.contact_uid = i.contact_uid
            JOIN applications a ON i.insured_uid = a.insured_uid
            WHERE c.email = :email
        """), {"email": session_data.email}).fetchone()


        if app_match:
            application_uid = app_match[0]
    finally:
        phoenix_db.close()

    userDTO = UserResponseDTO(
        email=session_data.email,
        applicationUid=application_uid
    )

    user_role = "NOT_USER"

    if user:
        userDTO.userId = user.id
        
        isApproved = False

        for agency_user in user.agency_users:
            agency = agency_user.agency

            agency_approved = True if agency.approved == 1 else False

            if agency_approved:
                isApproved = True if agency_user.deleted_at is None else False
            
            userDTO.agencyUid = agency.agency_uid
        
        isAdmin = False
        user_role = "AGENCY_MEMBER"
        isInsured=False
        for role_user in user.role_users:
            if role_user.role.id == ADMIN:
                isAdmin = True
                user_role = "ADMIN"
                break
            if role_user.role.id == AGENCY_ADMIN:
                isAdmin = True
                user_role = "AGENCY_ADMIN"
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
        user_role = user_role
    )
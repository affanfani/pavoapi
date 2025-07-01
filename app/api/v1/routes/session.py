import json
from types import SimpleNamespace
import os

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session, aliased, contains_eager, joinedload, subqueryload

from app.models.agency_users import AgencyUser
from app.models.user_roles import UserRole
from app.models.users import User
from app.models.signatures import Signature

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.roles import (ADMIN, AGENCY_ADMIN,AGENCY_MEMBER)

from app.db.database import session_scope
from app.constants import constants


router = APIRouter()

ADMIN = ADMIN
AGENCY_ADMIN = AGENCY_ADMIN
AGENCY_MEMBER = AGENCY_MEMBER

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
    if user:
        signature = db.query(Signature).filter(Signature.email == session_data.email).first()
        if signature:
            signature_file = signature.signature_file

    userDTO = UserResponseDTO(
        email=session_data.email,
    )

    user_role = constants.NO_ROLE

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
        user_role = constants.ROLE_AGENCY_MEMBER
        active_roles = [
            ru for ru in user.role_users 
            if ru.deleted_at is None or str(ru.deleted_at) == '0000-00-00 00:00:00'
        ]
        for role_user in active_roles:            
            if role_user.role.id == ADMIN:
                isAdmin = True
                user_role = constants.ROLE_ADMIN
                break
            if role_user.role.id == AGENCY_ADMIN:
                isAdmin = True
                user_role = constants.ROLE_AGENCY_ADMIN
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
    
    return SessionResponseDTO(
        is_approved=isApproved,
        is_admin=isAdmin,
        account_exists=accountExists,
        user=userDTO,
        user_role = user_role
    )
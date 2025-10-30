import json
from types import SimpleNamespace
import os

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import text


from app.models.agency_users import AgencyUser
from app.models.user_roles import UserRole
from app.models.users import User
from app.models.signatures import Signature

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.roles import (ADMIN, AGENCY_ADMIN,AGENCY_MEMBER)

from app.db.database import session_scope
from app.constants import constants
from app.core.log import logger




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

        agency_flag_info = get_agency_flag(db, userDTO.agencyUid)
        logger.info("Agency Flag Info", extra={"agency_flag_info": agency_flag_info})
        if agency_flag_info:
            userDTO.agency_feature_flag = agency_flag_info.get("feature", "")
            userDTO.agency_feature_status = agency_flag_info.get("status", 0)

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


def get_agency_flag(db_portal, agency_uid: str):
    # Provider Info:
        agencies_flags = """
            SELECT 
                ag.feature,
                ag.status
            FROM 
                agencies_flags ag
            WHERE 
                ag.agency_uid = :agency_uid;
        """

        result = db_portal.execute(
            text(agencies_flags), {"agency_uid": agency_uid}
        )

        for row in result.mappings():
            return {
                "feature": row["feature"],
                "status": row["status"],
            }

        # providers = [
        #     {
        #         "provider_uid": row["provider_uid"],
        #         "name": row["provider_name"],
        #         "short_name": row["provider_short_name"],
        #         "approval_status": row["approval_status"],
        #     }
        #     for row in result.mappings()
        # ]
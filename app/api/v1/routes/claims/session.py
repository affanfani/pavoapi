from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session, joinedload

from app.models.signatures import Signature
from app.models.user_roles import UserRole
from app.models.users import User

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import CLAIMS_ADMIN, CLAIMS_MEMBER

from app.db.database import session_scope

router = APIRouter()

@router.post("/check")
async def check_session(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):  
    user = (
        db.query(User)
        .filter(User.email == session_data.email)
        .options(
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
    
    print(user.id)
    
    userDTO = UserResponseDTO(
        userId=user.id,
        email=session_data.email,
    )

    print(userDTO)

    if user:
        isApproved = True
        
        isAdmin = False
        for role_user in user.role_users:
            if role_user.role.id == CLAIMS_ADMIN:
                isAdmin = True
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
    )
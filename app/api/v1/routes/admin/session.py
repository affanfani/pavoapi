from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session, joinedload

from app.models.user_roles import UserRole
from app.models.users import User

from app.utils.exceptions import UnauthorizedException

from app.db.database import session_scope

router = APIRouter()

ADMIN = 1

@router.post("/check", status_code=204)
async def check_session(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):  
    print("--> checking session")
    print(session_data)
    
    user = (
        db.query(User)
        .filter(
            User.email == session_data.email,
            UserRole.role_id == ADMIN
        )
        .options(
            joinedload(User.role_users).joinedload(UserRole.role)
        )
        .first()
    )

    if user:
        isAdmin = True
    #    for role_user in user.role_users:
    #        role = role_user.role
    #        isAdmin = True if role.id == ADMIN else False
        

    else:
        isAdmin = False
    
    if isAdmin:
        return
    else:
        raise  UnauthorizedException(detail="UnAuthorized")
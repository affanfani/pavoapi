from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends, Request
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from fastapi import HTTPException

from app.db.database import session_scope, session_scope_phoenix
from app.schemas.user import UserUpdateRequestDTO

from app.services.admin.user import UserService
from app.core.log import logger


router = APIRouter()


@router.post("")
async def create_user(    
    request: UserUpdateRequestDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    userService = UserService(db)

    return await userService.create_user(request)

@router.put("/{user_id}")
async def update_user_by_id(
    user_id: int,
    request: UserUpdateRequestDTO,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    user_service = UserService(db, phoenix_db)

    return user_service.update_user_by_id(user_id, request)

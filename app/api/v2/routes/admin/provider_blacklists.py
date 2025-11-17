from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException

from app.db.database import session_scope, session_scope_phoenix
from app.schemas.provider_agency import ProviderAgencyCreateRequestDTO, ProviderAgencyRequestDTO
from app.services.admin.user import UserService


router = APIRouter()


@router.put("/{id}")
async def update_provider_blacklists_by_id(
    id: int,
    db: Session = Depends(session_scope),    
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    user_service = UserService(db)

    return await user_service.update_provider_blacklists_by_id(id, session_data)

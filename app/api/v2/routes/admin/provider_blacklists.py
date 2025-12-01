from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException

from app.db.database import session_scope
from app.schemas.provider_blacklist import ProviderBlacklistCreateRequestDTO, ProviderBlacklistRequestDTO
from app.services.admin.provider_blacklist_service import ProviderBlacklistService


router = APIRouter()


@router.post("")
async def create_provider_blacklist(    
    request: ProviderBlacklistCreateRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    provider_blacklist_service = ProviderBlacklistService(db)

    return await provider_blacklist_service.create_provider_blacklist(request, session_data)


@router.put("/{id}")
async def update_provider_blacklists_by_id(
    id: int,
    request: ProviderBlacklistRequestDTO,
    db: Session = Depends(session_scope),    
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    provider_blacklist_service = ProviderBlacklistService(db)

    return await provider_blacklist_service.update_provider_blacklists_by_id(id, request, session_data)


@router.delete("/provider_uid/{provider_uid}/record_uid/{record_uid}")
async def delete_provider_blacklist_by_provider_uid(
    provider_uid: str, 
    record_uid: str,
    db: Session = Depends(session_scope),    
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    provider_blacklist_service = ProviderBlacklistService(db)

    return await provider_blacklist_service.delete_provider_blacklist_by_provider_uid(provider_uid, record_uid, session_data)

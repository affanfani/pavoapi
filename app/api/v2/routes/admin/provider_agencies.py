from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException

from app.db.database import session_scope, session_scope_phoenix
from app.schemas.provider_agency import ProviderAgencyCreateRequestDTO, ProviderAgencyRequestDTO
from app.services.admin.provider_agency_service import ProviderAgencyService


router = APIRouter()


@router.post("")
async def create_provider_agency(    
    request: ProviderAgencyCreateRequestDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    provider_agency_service = ProviderAgencyService(db)

    return await provider_agency_service.create_provider_agency(request, session_data)

@router.put("/provider_uid/{provider_uid}/agency_uid/{agency_uid}")
async def update_provider_agency_by_uids(
    provider_uid: str,
    agency_uid: str,
    request: ProviderAgencyRequestDTO,
    db: Session = Depends(session_scope),    
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    provider_agency_service = ProviderAgencyService(db)

    return await provider_agency_service.update_provider_agency_by_uids(provider_uid, agency_uid, request, session_data)

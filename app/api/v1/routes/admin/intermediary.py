from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix, session_scope
from app.services.admin.intermediary import IntermediaryServices
from app.utils.roles import ADMIN
from app.schemas.intermediaries import IntermediaryApprovalRequestDTO



router = APIRouter()

@router.get("")
async def get_intermediaries(
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    intermediaryService = IntermediaryServices(db)

    return intermediaryService.get_all_intermediaries()

@router.put("/{intermediary_uid}/update_approval")
async def update_intermediary_approval(
    intermediary_uid: str,
    payload: IntermediaryApprovalRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    if ADMIN not in getattr(session_data, "roles", []):
        raise UnauthorizedException(detail="Access denied. Admins only.")

    service = IntermediaryServices(db)
    
    return await service.update_intermediary_approval(intermediary_uid, payload)
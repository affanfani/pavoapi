from types import SimpleNamespace
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope
from app.services.admin.intermediary import IntermediaryServices
from app.schemas.intermediaries import IntermediaryApprovalRequestDTO
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN


router = APIRouter()


@router.get("/list")
async def list_intermediaries(
    intermediary_uid: str = "",
    name: str = "",
    offset: int = 0,
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    intermediaryService = IntermediaryServices(db)

    return intermediaryService.list(intermediary_uid, name, offset, limit, count)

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
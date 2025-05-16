from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix
from app.services.admin.carriers import CarriersServices
from app.utils.roles import ADMIN
from app.schemas.carriers import CarrierApprovalRequestDTO
from app.db.database import session_scope



router = APIRouter()

@router.get("")
async def get_carriers(
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    carriersServices = CarriersServices(db)

    return carriersServices.get_all_carriers()

@router.put("/{carrier_uid}/update_approval", tags=["admin"])
async def update_carrier_approval(
    carrier_uid: str,
    payload: CarrierApprovalRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    if ADMIN not in getattr(session_data, "roles", []):
        raise UnauthorizedException(detail="Access denied. Admins only.")

    service = CarriersServices(db)
    
    return await service.update_carrier_approval(carrier_uid, payload)
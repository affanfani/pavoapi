from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from types import SimpleNamespace
from typing import Dict, Any
from pydantic import BaseModel
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix
from app.services.admin.carriers import CarriersServices
from app.utils.roles import ADMIN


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

class CarrierUpdateSchema(BaseModel):
    approved: bool

@router.put("/{carrier_uid}")
async def update_carrier(
    carrier_uid: str,
    data: CarrierUpdateSchema,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    carriersServices = CarriersServices(db)
    
    # Update carrier using the service
    carriersServices.update_carrier_approval(carrier_uid, data.approved)
    
    return {"message": "Carrier updated successfully"}
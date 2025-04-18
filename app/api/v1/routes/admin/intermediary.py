from fastapi import APIRouter, Depends, Body
from sqlalchemy.orm import Session
from types import SimpleNamespace
from typing import Dict, Any
from pydantic import BaseModel
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix
from app.services.admin.intermediary import IntermediaryServices
from app.utils.roles import ADMIN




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

class IntermediaryUpdateSchema(BaseModel):
    approved: bool

@router.put("/{intermediary_uid}")
async def update_intermediary(
    intermediary_uid: str,
    data: IntermediaryUpdateSchema,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    intermediaryService = IntermediaryServices(db)
    
    # Update intermediary using the service
    intermediaryService.update_intermediary_approval(intermediary_uid, data.approved)
    
    return {"message": "Intermediary updated successfully"}
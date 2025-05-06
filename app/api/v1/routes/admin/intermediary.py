from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix
from app.services.admin.intermediary import IntermediaryServices
from app.schemas.intermediaries import AdminIntermediaryDTO
from app.utils.roles import ADMIN




router = APIRouter()

def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

@router.get("")
async def get_intermediaries(
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    
    validate_roles(session_data)
    intermediaryService = IntermediaryServices(db)
    return intermediaryService.get_intermediaries()

@router.post("")
async def create_intermediary(
    intermediary_data: AdminIntermediaryDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    
    validate_roles(session_data)
    intermediaryService = IntermediaryServices(db)
    return await intermediaryService.create_intermediary(intermediary_data)
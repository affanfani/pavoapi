from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope_phoenix, session_scope
from app.schemas.intermediaries import IntermediaryApprovalRequestDTO
from app.services.admin.intermediary import IntermediaryServices
from app.utils.exceptions import UnauthorizedException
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

@router.put("/{intermediary_uid}/update_approval")
async def update_intermediary_approval(
    intermediary_uid: str,
    payload: IntermediaryApprovalRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Updates the approval status of a intermediary.

    This operation is restricted to users with the ADMIN role. Raises an
    exception if the user lacks the required permissions.

    Args:
        intermediary_uid (str): Unique identifier of the intermediary to update.
        payload (IntermediaryApprovalRequestDTO): Data required to update the intermediary's approval status.
        db (Session): Database session dependency.
        session_data (SimpleNamespace): Session data of the authenticated user.

    Returns:
        Any: The result of the approval update operation, as returned by the service layer.

    Raises:
        UnauthorizedException: If the authenticated user does not have the ADMIN role.
    """
    if ADMIN not in getattr(session_data, "roles", []):
        raise UnauthorizedException(detail="Access denied. Admins only.")

    service = IntermediaryServices(db)
    
    return await service.update_intermediary_approval(intermediary_uid, payload)
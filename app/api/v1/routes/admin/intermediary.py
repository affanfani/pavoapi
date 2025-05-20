from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope_phoenix, session_scope
from app.schemas.intermediaries import IntermediaryApprovalRequestDTO
from app.services.admin.intermediary import IntermediaryServices
from app.schemas.intermediaries import AdminIntermediaryDTO
from app.utils.exceptions import UnauthorizedException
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
    """
    Retrieve a list of intermediaries along with their associated providers.

    This endpoint validates user roles and returns a structured list of all
    intermediaries, including their related provider data, by performing joins
    between the `intermediaries`, `provider_intermediaries`, and `providers` tables.

    Returns:
        IntermediariesResponseDTO: A list of intermediaries with nested provider details.
    """
    
    validate_roles(session_data)
    intermediaryService = IntermediaryServices(db)
    return intermediaryService.get_intermediaries()

@router.post("")
async def create_intermediary(
    intermediary_data: AdminIntermediaryDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Create a new intermediary along with its address.

    This endpoint:
    - Ensures no intermediary already exists at the provided address.
    - Inserts a new address and intermediary record into the database.

    Args:
        intermediary_data (AdminIntermediaryDTO): The input data for the intermediary and its address.

    Raises:
        ExistsException: If an intermediary already exists at the given address.
        BadRequestException: If an error occurs during the creation process.
    """
    
    validate_roles(session_data)
    intermediaryService = IntermediaryServices(db)
    return await intermediaryService.create_intermediary(intermediary_data)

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
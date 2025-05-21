from types import SimpleNamespace

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope, session_scope_phoenix
from app.schemas.carriers import AdminCarrierDTO, CarrierApprovalRequestDTO
from app.services.admin.carriers import CarriersServices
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
async def get_carriers(
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Retrieve a list of carriers with their associated providers.

    - Requires authenticated session with appropriate roles.
    - Returns a list of carriers and their linked providers.

    Returns:
        CarriersListResponseDTO: A list of carriers with provider details.
    """

    validate_roles(session_data)
    carriersServices = CarriersServices(db)
        
    return carriersServices.get_carriers()

@router.post("")
async def create_carrier(
    carrier_data: AdminCarrierDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Create a new carrier and its associated address.

    - Checks for duplicate carrier at the given address.
    - Inserts both address and carrier records if valid.

    Args:
        carrier_data (AdminCarrierDTO): Carrier and address details.

    Returns:
        dict: Success response or raises exception on error.
    """

    validate_roles(session_data)
    carriersServices = CarriersServices(db)
    return await carriersServices.create_carrier(carrier_data)

@router.put("/{carrier_uid}/update_approval")
async def update_carrier_approval(
    carrier_uid: str,
    payload: CarrierApprovalRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Updates the approval status of a carrier.

    This operation is restricted to users with the ADMIN role. Raises an
    exception if the user lacks the required permissions.

    Args:
        carrier_uid (str): Unique identifier of the carrier to update.
        payload (CarrierApprovalRequestDTO): Data required to update the carrier's approval status.
        db (Session): Database session dependency.
        session_data (SimpleNamespace): Session data of the authenticated user.

    Returns:
        Any: The result of the approval update operation, as returned by the service layer.

    Raises:
        UnauthorizedException: If the authenticated user does not have the ADMIN role.
    """
    if ADMIN not in getattr(session_data, "roles", []):
        raise UnauthorizedException(detail="Access denied. Admins only.")

    service = CarriersServices(db)
    
    return await service.update_carrier_approval(carrier_uid, payload)
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.db.database import session_scope_phoenix
from app.services.admin.carriers import CarriersServices
from app.schemas.carriers import AdminCarrierDTO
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
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace


from app.core.middleware.oauth import oauth_middleware


from app.services.admin.line_of_business import LineOfBusinessAdminService
from app.repository.line_of_businees_repository import LineOfBusinessRepository
from app.utils.pavo_api import PavoAPI
from app.core.log import logger
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN


router = APIRouter()

repository = LineOfBusinessRepository(pavo_api=PavoAPI())
service = LineOfBusinessAdminService(repository=repository)


@router.get("")
async def list_lobs(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint to list all lines of business (LOBs).
    This endpoint retrieves a list of all available lines of business. It requires
    a valid session and appropriate user roles to access the data.
    Args:
        db (Session): Database session dependency, automatically injected.
        session_data (SimpleNamespace): Session data dependency, automatically injected,
            containing user authentication and authorization information.
    Returns:
        List: A list of lines of business retrieved from the service layer.
    Raises:
        HTTPException: If the user does not have the required roles to access this endpoint.
    """

    logger.info(
        "Listing lines of business",
        extra={"email": session_data.email}
    )
    
    validate_roles(session_data)
    return service.list()


def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        logger.warning(
            "Unauthorized access attempt",
            extra={"email": session_data.email, "roles": roles}
        )
        raise UnauthorizedException(detail="Access denied. Admins only.")
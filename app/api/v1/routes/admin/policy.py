from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN
from app.db.database import session_scope_phoenix

from app.schemas.policy import PolicyDTO
from app.repository.policy_repository import PolicyRepository
from app.services.admin.policy import PolicyService
from app.core.log import logger
from app.utils.pavo_api import PavoAPI


router = APIRouter()

repository = PolicyRepository(pavo_api=PavoAPI())
service = PolicyService(repository=repository)

@router.patch("/{policy_uid}")
async def update_policy(
    policy_uid: str,
    policy_info: PolicyDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Update an existing policy.

    This endpoint allows updating the details of a policy identified by its unique ID.

    Args:
        policy_uid (str): The unique identifier of the policy to be updated.
        policy_info (PolicyDTO): The data transfer object containing the updated policy information.
        db (Session): The database session dependency.
        session_data (SimpleNamespace): The session data obtained from the OAuth middleware.

    Returns:
        dict: The updated policy information.

    Raises:
        HTTPException: If the user does not have the required roles or if the policy update fails.
    """
    logger.info(
            "Updating policy",
            extra={"policy_uid": policy_uid}
        )

    validate_roles(session_data)
    return service.update_policy(policy_uid, policy_info, session_data)



def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        logger.warning(
            "Unauthorized access attempt",
            extra={"user_id": session_data.user_id, "roles": roles}
        )
        raise UnauthorizedException(detail="Access denied. Admins only.")
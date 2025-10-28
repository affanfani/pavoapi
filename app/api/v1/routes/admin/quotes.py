from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope_phoenix

from app.schemas.quote import QuoteDTO
from app.repository.quote_repository import QuoteRepository
from app.services.admin.quote_service import QuoteService
from app.core.log import logger
from app.utils.pavo_api import PavoAPI


router = APIRouter()

repository = QuoteRepository(pavo_api=PavoAPI())
service = QuoteService(repository=repository)

@router.put("/{quote_uid}")
async def update_quote(
    quote_uid: str,
    request: QuoteDTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Update an existing policy.
    This endpoint allows updating the details of a policy identified by its unique ID.
    Args:
        quote_uid (str): The unique identifier of the policy to be updated.
        request (PolicyDTO): The data transfer object containing the updated policy information.
        db (Session): The database session dependency.
        session_data (SimpleNamespace): The session data obtained from the OAuth middleware.
    Returns:
        dict: The updated policy information.
    Raises:
        HTTPException: If the user does not have the required roles or if the policy update fails.
    """
    logger.info(
            "Updating policy",
            extra={"quote_uid": quote_uid}
        )

    return service.update_quote(quote_uid, request, session_data)
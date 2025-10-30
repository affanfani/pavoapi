import base64, io
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope_phoenix

from app.schemas.quote import UpdateQuoteBase64DTO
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
    request: UpdateQuoteBase64DTO,
    session_data: SimpleNamespace = Depends(oauth_middleware),    
):
    """
    Update an existing quote.
    This endpoint allows updating the details of a quote identified by its unique ID.
    Args:
        quote_uid (str): The unique identifier of the quote to be updated.
        request (UpdateQuoteBase64DTO): The data transfer object containing the updated quote information.
        db (Session): The database session dependency.
        session_data (SimpleNamespace): The session data obtained from the OAuth middleware.
    Returns:
        dict: The updated quote information.
    Raises:
        HTTPException: If the user does not have the required roles or if the quote update fails.
    """
    logger.info(
            "Updating quote",
            extra={"quote_uid": quote_uid}
        )

    if request.upload_file_base64:
        logger.info("LINAA Archivo recibido en Base64", extra={"quote_uid": quote_uid})
        file_bytes = base64.b64decode(request.upload_file_base64)
        
    
    try:        
        result = service.update_quote(quote_uid, request, session_data)
        return result
    except Exception as e:
        logger.exception(f"Error updating quote: {e}")
        raise HTTPException(status_code=500, detail=str(e))
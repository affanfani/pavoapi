from datetime import datetime
import decimal
from sqlalchemy.orm import Session
from app.schemas.quote import UpdateQuoteDTO
from app.repository.quote_repository import QuoteRepository
from app.constants import constants 
from app.core.log import logger


class QuoteService:
    """
    Service class for managing Quotes.
    """

    def __init__(self, repository: QuoteRepository):
        """
        Initialize the QuoteService with a repository.
        :param repository: Instance of QuoteRepository
        """
        self.repository = repository


    def update_quote(self, quote_uid: str, request: UpdateQuoteDTO, session_data):
        """
        Updates an existing quote with the provided information.
        Args:
            quote_uid (str): The unique identifier of the quote to be updated.
            request (QuoteDTO): An object containing the updated quote details.
            session_data: Session-specific data for the current operation (type unspecified).
        Returns:
            The result of the quote modification operation, as returned by the repository.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_QUOTE_SERVICE,
            extra={
                "quote_uid": quote_uid,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        convert_quote_info = request.model_dump(exclude_unset=True, exclude_none=True)

        def sanitize_data(data):
            if isinstance(data, dict):
                return {k: sanitize_data(v) for k, v in data.items()}
            elif isinstance(data, list):
                return [sanitize_data(i) for i in data]
            elif isinstance(data, decimal.Decimal):
                return float(data)
            elif isinstance(data, datetime):
                return data.isoformat()
            else:
                return data

        clean_data = sanitize_data(convert_quote_info)

        return self.repository.update_quote(quote_uid, clean_data)
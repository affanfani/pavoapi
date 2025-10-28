from sqlalchemy.orm import Session
from app.schemas.quote import QuoteDTO
from app.repository.quote_repository import QuoteRepository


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


    def update_quote(self, quote_uid: str, request: QuoteDTO, session_data):
        """
        Updates an existing quote with the provided information.
        Args:
            quote_uid (str): The unique identifier of the quote to be updated.
            request (QuoteDTO): An object containing the updated quote details.
            session_data: Session-specific data for the current operation (type unspecified).
        Returns:
            The result of the quote modification operation, as returned by the repository.
        """

        convert_quote_info = request.dict()

        return self.repository.update_policy(quote_uid, convert_quote_info)
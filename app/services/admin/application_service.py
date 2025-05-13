from app.repository.application_repository import ApplicationRepository

class ApplicationAdminService:
    """
    Service class for managing ApplicationAdminService.
    """
    def __init__(self, repository: ApplicationRepository):
        """
        Initializes the ApplicationAdminService service with the given repository.
        Args:
            repository (ApplicationRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    
    def refrest_application_quote(self, quote_uid: str):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """


        return self.repository.refrest_application_quote(quote_uid)


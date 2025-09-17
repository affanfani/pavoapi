from app.repository.application_repository import ApplicationRepository
from app.schemas.application import ApplicationDTORefreshQuote, ApplicationRequestDTO, ApplicationResponseDTO
import uuid
from app.core.log import logger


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
    
    def refrest_application_quote(self, quote_uid: str, quote_info: ApplicationDTORefreshQuote):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """

        quote_info = quote_info.dict()


        return self.repository.refrest_application_quote(quote_uid, quote_info)
    
    def update_application(self, application_uid, application: ApplicationRequestDTO):
        application.uid = application_uid

        body_data = self.create_application_body_data(application, application_uid)
        
        extra_headers = {"Idempotency-Key": str(uuid.uuid4())}

        return self.repository.update_application(body_data, extra_headers=extra_headers)
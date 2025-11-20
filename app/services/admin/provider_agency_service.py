from sqlalchemy.orm import Session
from datetime import datetime
from app.utils.pavo_api import PavoAPI
from app.repository.provider_agency_repository import ProviderAgencyRepository
from app.schemas.provider_agency import ProviderAgencyCreateRequestDTO, ProviderAgencyRequestDTO
from app.core.log import logger
from app.constants import constants


class ProviderAgencyService:
    """
    Service class for managing ProviderAgencyService.
    """
    def __init__(self, db: Session):
        """
        Initializes the ProviderAgencyService service with the given repository.
        Args:
            repository (ProviderAgencyRepository): The repository instance used to interact
                with the line of business data.
        """
        self.db = db
        self.api = PavoAPI()
        self.repository = ProviderAgencyRepository(self.db, self.api)
    

    async def create_provider_agency(self, request: ProviderAgencyCreateRequestDTO, session_data):
        """
        Creates a new provider agency by sending the request data to the repository.

        Logs the request details and delegates the creation process to the repository.

        Args:
            request (ProviderAgencyCreateRequestDTO): The data needed to create the new provider agency.
            session_data: Information related to the session, used for auditing or tracking.

        Returns:
            dict: The response from the repository, typically containing the newly created provider agency.

        Raises:
            HTTPException: If an error occurs while creating the provider agency.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_AGENCY_SERVICE,
            extra={"request": request}
        )
        
        return self.repository.create_provider_agency(request)
    
    
    async def update_provider_agency_by_id(self, id: int, request: ProviderAgencyRequestDTO, session_data):
        """
        Updates an existing provider agency using the provided ID and request data.

        Logs the request details and delegates the update process to the repository.

        Args:
            id (int): The ID of the provider agency to be updated.
            request (ProviderAgencyRequestDTO): The data containing the updated information for the provider agency.
            session_data: Information related to the session, used for auditing or tracking.

        Returns:
            dict: The response from the repository, typically containing the updated provider agency details.

        Raises:
            HTTPException: If an error occurs while updating the provider agency.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_AGENCY_SERVICE,
            extra={
                "id": id,
                "request": request
            }
        )

        return self.repository.update_provider_agency_by_id(id, request)

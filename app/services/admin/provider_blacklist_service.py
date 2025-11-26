from sqlalchemy.orm import Session
from datetime import datetime
from app.utils.pavo_api import PavoAPI
from app.schemas.provider_blacklist import ProviderBlacklistCreateRequestDTO, ProviderBlacklistRequestDTO
from app.repository.provider_blacklist_repository import ProviderBlacklistRepository
from app.core.log import logger
from app.constants import constants


class ProviderBlacklistService:
    """
    Service class for managing ProviderBlacklistsService.
    """
    def __init__(self, db: Session):
        """
        Initializes the ProviderBlacklistService service with the given repository.
        Args:
            repository (ProviderBlacklistRepository): The repository instance used to interact
                with the line of business data.
        """
        self.db = db
        self.api = PavoAPI()
        self.repository = ProviderBlacklistRepository(self.db, self.api)
    
    
    async def create_provider_blacklist(self, request: ProviderBlacklistCreateRequestDTO, session_data):
        """
        Creates a new provider blacklist entry.

        Logs the incoming request and delegates the creation process to the repository.

        Args:
            request (ProviderBlacklistCreateRequestDTO): The data for the new blacklist entry.
            session_data (dict): Session-specific data, often containing user info.

        Returns:
            dict: The response from the repository, typically the newly created entry or status.

        Raises:
            HTTPException: If there is an error during the repository call or API request. 
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST_SERVICE,
            extra={
                "payload": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        )
        
        return self.repository.create_provider_blacklist(request)
    

    async def update_provider_blacklists_by_id(self, id: int, request: ProviderBlacklistRequestDTO, session_data):
        """
        Updates an existing provider blacklist entry by its ID.

        Logs the incoming request and delegates the update process to the repository.

        Args:
            id (int): The ID of the provider blacklist entry to update.
            request (ProviderBlacklistRequestDTO): The updated data for the blacklist entry.
            session_data (dict): Session-specific data, typically containing user information.

        Returns:
            dict: The response from the repository, typically the updated entry or status.

        Raises:
            HTTPException: If an error occurs during the repository call or API request.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST_SERVICE,
            extra={
                "id": id,
                "payload": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        )

        return self.repository.update_provider_blacklists_by_id(id, request)
    
    
    async def delete_provider_blacklist_by_provider_uid(self, provider_uid: str, record_uid: str, session_data):
        """
        Deletes a provider blacklist entry based on the provider UID and record UID.

        Logs the request details and delegates the deletion process to the repository.

        Args:
            provider_uid (str): The UID of the provider to be removed from the blacklist.
            record_uid (str): The UID of the record associated with the provider.
            session_data (dict): Session-specific data, typically containing user information.

        Returns:
            dict: The response from the repository, typically indicating success or failure.

        Raises:
            HTTPException: If an error occurs during the repository call or API request.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST_SERVICE,
            extra={
                "provider_uid": provider_uid,
                "record_uid": record_uid
            }
        )

        return self.repository.delete_provider_blacklist_by_provider_uid(provider_uid, record_uid)

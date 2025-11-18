import os
from datetime import datetime
from app.schemas.provider_blacklist import ProviderBlacklistCreateRequestDTO, ProviderBlacklistRequestDTO
from app.repository.provider_blacklist_repository import ProviderBlacklistRepository
from app.core.log import logger
from app.constants import constants


class ProviderBlacklistService:
    """
    Service class for managing ProviderBlacklistsService.
    """
    def __init__(self, repository: ProviderBlacklistRepository):
        """
        Initializes the ProviderBlacklistService service with the given repository.
        Args:
            repository (ProviderBlacklistRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    
    
    def create_provider_blacklist(self, request: ProviderBlacklistCreateRequestDTO):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={"request": request}
        )
        
        return self.repository.create_provider_blacklist(request)
    

    def update_provider_blacklists_by_id(self, id: int, request: ProviderBlacklistRequestDTO):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={
                "id": id,
                "request": request
            }
        )

        return self.repository.update_provider_blacklists_by_id(id, request)

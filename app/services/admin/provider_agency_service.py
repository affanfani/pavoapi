import os
from datetime import datetime
from app.repository.provider_agency_repository import ProviderAgencyRepository
from app.schemas.provider_agency import ProviderAgencyCreateRequestDTO, ProviderAgencyRequestDTO
from app.core.log import logger
from app.constants import constants


class ProviderAgencyService:
    """
    Service class for managing ProviderAgencyService.
    """
    def __init__(self, repository: ProviderAgencyRepository):
        """
        Initializes the ProviderAgencyService service with the given repository.
        Args:
            repository (ProviderAgencyRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    

    def create_provider_agency(self, request: ProviderAgencyCreateRequestDTO):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={"request": request}
        )
        
        return self.repository.create_provider_agency(request)
    
    def update_provider_agency_by_uids(self, provider_uid: str, agency_uid: str, request: ProviderAgencyRequestDTO):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={
                "provider_uid": provider_uid,
                "agency_uid": agency_uid,
                "request": request
            }
        )

        return self.repository.update_provider_agency_by_uids(provider_uid, agency_uid, request)

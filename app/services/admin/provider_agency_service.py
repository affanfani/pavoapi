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
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_AGENCY_SERVICE,
            extra={"request": request}
        )
        
        return self.repository.create_provider_agency(request)
    
    async def update_provider_agency_by_id(self, id: int, request: ProviderAgencyRequestDTO, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_AGENCY_SERVICE,
            extra={
                "id": id,
                "request": request
            }
        )

        return self.repository.update_provider_agency_by_id(id, request)

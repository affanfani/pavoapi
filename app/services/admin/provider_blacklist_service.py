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
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST_SERVICE,
            extra={"request": request}
        )
        
        return self.repository.create_provider_blacklist(request)
    

    async def update_provider_blacklists_by_id(self, id: int, request: ProviderBlacklistRequestDTO, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST_SERVICE,
            extra={
                "id": id,
                "request": request
            }
        )

        return self.repository.update_provider_blacklists_by_id(id, request)
    
    
    async def delete_provider_blacklist_by_provider_uid(self, provider_uid: str, record_uid: str, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST_SERVICE,
            extra={
                "provider_uid": provider_uid,
                "record_uid": record_uid
            }
        )

        return self.repository.delete_provider_blacklist_by_provider_uid(provider_uid, record_uid)

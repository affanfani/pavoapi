from app.repository.application_file_repository import ApplicationFileRepository
from app.schemas.application_file import AdminUpdateApplicationFileRequestDTO
from app.core.log import logger
from app.constants import constants


class ApplicationFileService:
    """
    Service class for managing ApplicationAdminService.
    """
    def __init__(self, repository: ApplicationFileRepository):
        """
        Initializes the ApplicationFileService service with the given repository.
        Args:
            repository (ApplicationFileRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    
    def update_replace_file(self, file_id, application_uid, file, type, name):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_FILE_SERVICE,
            extra={"file_id": file_id}
        )
               
        return self.repository.update_replace_file(file_id, application_uid, file, type, name)
    
    def update_replace_file_pfa(self, name, application_uid, newfile):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_FILE_SERVICE,
            extra={"name": name}
        )
               
        return self.repository.update_replace_file_pfa(name, application_uid, newfile)
    
    def delete_application_file(self, file_id):
        
        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE_SERVICE,
            extra={"file_id": file_id}
        )
               
        return self.repository.delete_application_file(file_id)
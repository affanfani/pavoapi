from app.repository.application_file_repository import ApplicationFileRepository
from app.schemas.application import ApplicationDTORefreshQuote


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
    
    
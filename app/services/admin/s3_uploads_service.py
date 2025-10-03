import os
from io import BytesIO
from datetime import datetime
from urllib.parse import urlparse
from fastapi import UploadFile
from app.repository.s3_uploads_repository import S3UploadsRepository
from app.core.log import logger
from app.constants import constants



class S3UploadsService:
    """
    Service class for managing S3UploadsService.
    """
    def __init__(self, repository: S3UploadsRepository):
        """
        Initializes the S3UploadsRepository service with the given repository.
        Args:
            repository (S3UploadsRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
            
    
    def get_s3_uploads_by_applicationuid(self, application_uid: str) -> str:
        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE_SERVICE,
            extra={"application_uid": application_uid}
        )
               
        return self.repository.get_s3_uploads_by_applicationuid(application_uid)    

    
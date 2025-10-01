import os
from io import BytesIO
from datetime import datetime
from fastapi import UploadFile
from app.repository.application_file_repository import ApplicationFileRepository
from app.schemas.application_file import AdminReplaceFileRequestDTO, AdminUpdateApplicationFileRequestDTO
from app.core.log import logger
from app.constants import constants
from app.utils.aws import s3, generate_replace_presigned_url, BUCKET_NAME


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
        
    def generate_presigned_replace(self, payload: AdminReplaceFileRequestDTO):  
        logger.info(
            "Generate presigned replace",
            extra={
                "filename": payload.filename, 
                "application_uid": payload.application_uid, 
                "file_category": payload.file_category, 
                "content_type": payload.content_type
            }
        )
        
        response = generate_replace_presigned_url(
            filename = payload.filename, 
            application_uid = payload.application_uid, 
            file_category = payload.file_category, 
            content_type = payload.content_type
        )
        
        logger.info(
            "Respopnse generate_replace_presigned_url: ",
            extra={
                "response": response
            }
        )
        return response
    
    def replace_file(
        self, 
        file: UploadFile, 
        application_uid: str,
        file_category: str,
        filename: str
    ):
        """
        Upload the file to S3 in the correct location according to file_category
        """
        try:
            filename = os.path.basename(file.filename)
            now = datetime.now()
            year_month = now.strftime("%Y/%m")

            if file_category in ("PFA", "Signed PFA", "SIGNEDPFA"):
                s3_key = f"{year_month}/SIGNED_PFA/{application_uid}/{filename}"
            else:
                #s3_key = f"{year_month}/DOCUMENTS/{application_uid}/{filename}"
                s3_key = filename

            file_obj = BytesIO(file.file.read()) 
            s3.upload_fileobj(file_obj, BUCKET_NAME, s3_key)

            logger.info(f"Replaced file in S3 at key: {s3_key}")
            
            return {
                "message": "File replaced successfully",
                "s3_key": s3_key,
                "filename": filename
            }

        except Exception as e:
            logger.error(f"Error replacing file in S3: {e}")
            return {"error": str(e)}
            
    def update_replace_file(self, file_id: int, payload_data: dict):
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_FILE_SERVICE,
            extra={"file_id": file_id}
        )
               
        return self.repository.update_replace_file(file_id, payload_data)
    
    def replace_and_update_file(
        self,
        file: UploadFile,
        file_id: str,
        application_uid: str,
        file_category: str,
        filename: str,
        content_type: str
    ):
        """
        Replaces the file in S3 and updates the application file record in DB.
        """       
        s3_result = self.replace_file(
            file=file,
            application_uid=application_uid,
            file_category=file_category,
            filename=filename
        )

        if "error" in s3_result:           
            return {"error": s3_result["error"]}
        
        payload_data = {
            "name": s3_result["filename"],
            "type": file_category,
            "url": s3_result["s3_key"], 
        }
        
        update_result = self.update_replace_file(file_id, payload_data)

        return update_result
    
    def delete_application_file(self, file_id):
        
        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE_SERVICE,
            extra={"file_id": file_id}
        )
               
        return self.repository.delete_application_file(file_id)
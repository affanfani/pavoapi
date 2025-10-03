import os
from io import BytesIO
from datetime import datetime
from urllib.parse import urlparse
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
            
    
    def get_s3_key_from_url(self, original_url_or_key: str) -> str:
        if not original_url_or_key.startswith("http"):
            return original_url_or_key
        
        parsed = urlparse(original_url_or_key)
        return parsed.path.lstrip("/")

    def replace_pfa_file(self, file: UploadFile, application_uid: str, original_url: str):
        """
        Replaces a PFA/Signed PFA file in S3 without touching the database.
        """
        try:            
            s3_key = self.get_s3_key_from_url(original_url)
            # separate extension
            replaced_key = s3_key.rsplit('.', 1)  
            replaced_key = f"{replaced_key[0]}_replaced.{replaced_key[1]}"
            s3.copy_object(Bucket=BUCKET_NAME, CopySource={'Bucket': BUCKET_NAME, 'Key': s3_key}, Key=replaced_key)
            # delete the original temporary file before uploading the new one
            s3.delete_object(Bucket=BUCKET_NAME, Key=s3_key) 

            logger.info(f"Uploading PFA to S3 key: {s3_key}")
            
            file.file.seek(0)
            file_obj = BytesIO(file.file.read())            
            s3.upload_fileobj(
                file_obj, 
                BUCKET_NAME, 
                s3_key,
                ExtraArgs={
                    "ContentType": file.content_type,
                    "CacheControl": "no-cache, no-store, must-revalidate"
                }
            )

            logger.info(f"PFA file replaced in S3 at key: {s3_key}, original renamed to: {replaced_key}")

            file_url = f"https://{BUCKET_NAME}.s3.amazonaws.com/{s3_key}"
            return {
                "message": "PFA file replaced successfully",
                "url": file_url
            }

        except Exception as e:
            logger.error(f"Error replacing PFA file in S3: {e}")
            return {"error": str(e)}
    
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
            year_month_day = now.strftime("%Y/%m/%d")

            if file_category in ("PFA", "Signed PFA", "SIGNEDPFA"):
                s3_key = f"/SIGNED_PFA/{year_month_day}/{application_uid}/{filename}"
            else:
                s3_key = f"DOCUMENTS/{year_month_day}/{application_uid}/{filename}"
                #s3_key = filename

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
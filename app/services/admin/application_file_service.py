import os
from io import BytesIO
from datetime import datetime
from urllib.parse import urlparse
from fastapi import UploadFile
from app.repository.application_file_repository import ApplicationFileRepository
from app.schemas.application_file import AdminReplaceFileRequestDTO, AdminUpdateApplicationFileRequestDTO
from app.core.log import logger
from app.constants import constants
from app.utils.aws import s3, BUCKET_NAME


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
        """
        Extracts the S3 object key from a given URL or returns it as-is if it's already a relative key.

        This method is used to ensure that the correct S3 key is obtained from either a full
        Amazon S3 URL (e.g., "https://bucket-name.s3.amazonaws.com/path/to/file.pdf")
        or a relative key stored in the database (e.g., "2025/09/DOCUMENTS/app_123/file.pdf").
        When a full URL is provided, it removes the protocol, domain, and leading slashes
        to return only the object path.

        Args:
            original_url_or_key (str): The original S3 file reference, which can be either
                a full URL or a relative key.

        Returns:
            str: The extracted S3 key (relative path inside the bucket).
        """    
        if not original_url_or_key.startswith("http"):
            return original_url_or_key
        
        parsed = urlparse(original_url_or_key)
        return parsed.path.lstrip("/")

    def replace_pfa_file(self, file: UploadFile, application_uid: str, original_url: str):
        """
        Replaces an existing PFA (or signed PFA) file stored in Amazon S3 without modifying the database record.

        This method performs the following steps:
        1. Extracts the S3 key from the provided `original_url`.
        2. Creates a backup copy of the original file in S3 by appending "_replaced" to its filename.
        3. Deletes the original file from S3.
        4. Uploads the new file to the same S3 key as the original.
        5. Returns the public URL of the newly uploaded file.

        Args:
            file (UploadFile): 
                The new PFA file to upload. It should be an instance of FastAPI's `UploadFile` containing the file stream and metadata.
            application_uid (str): 
                The unique identifier of the related application. (Currently unused but reserved for potential future logic.)
            original_url (str): 
                The full S3 URL or relative key of the existing PFA file to be replaced.

        Returns:
            dict: A dictionary containing:
                - `"message"` (str): Confirmation message if the replacement succeeds.
                - `"url"` (str): The public S3 URL of the newly uploaded file.
                - `"error"` (str): Error message if an exception occurs during processing.

        Raises:
            Exception: Captures and logs any errors related to S3 operations (copy, delete, or upload).

        Notes:
            - The original file is renamed before being deleted to preserve a temporary backup (`*_replaced` suffix).
            - Cache control headers are set to prevent caching of the new file (`no-cache, no-store, must-revalidate`).
            - The database is not updated in this operation; it only affects the S3 file content.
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
        Uploads or replaces a file in Amazon S3 in the appropriate directory based on its category.

        This method organizes files into S3 folders depending on the `file_category`. 
        - Files in the "PFA", "Signed PFA", or "SIGNEDPFA" categories are stored under the `/SIGNED_PFA/` path.
        - All other files are stored under the `/DOCUMENTS/` path.
        The upload path also includes the current date (year/month/day) and the corresponding `application_uid`.

        Args:
            file (UploadFile):
                The file to upload, provided as a FastAPI `UploadFile` object that includes 
                file content and metadata.
            application_uid (str):
                The unique identifier of the related application, used to organize files in S3 folders.
            file_category (str):
                The category of the file, which determines the destination folder in S3.
                Examples: `"PFA"`, `"Signed PFA"`, `"DOCUMENT"`, etc.
            filename (str):
                The original name of the file. It is sanitized with `os.path.basename` to 
                avoid directory traversal issues.

        Returns:
            dict: A dictionary containing:
                - `"message"` (str): A confirmation message if the upload succeeds.
                - `"s3_key"` (str): The full S3 key (path) where the file was stored.
                - `"filename"` (str): The sanitized name of the uploaded file.
                - `"error"` (str): An error message if an exception occurs during upload.

        Raises:
            Exception: Logs and returns any errors that occur during the file upload to S3.

        Notes:
            - The folder structure in S3 follows this pattern:
                `/SIGNED_PFA/YYYY/MM/DD/<application_uid>/<filename>` 
                or 
                `/DOCUMENTS/YYYY/MM/DD/<application_uid>/<filename>`
            - The database is not modified; only the file content in S3 is updated.
            - Logging is used to record the uploaded S3 key for traceability.
        """
        try:
            filename = os.path.basename(file.filename)
            now = datetime.now()
            year_month_day = now.strftime("%Y/%m/%d")

            if file_category in ("PFA", "Signed PFA", "SIGNEDPFA"):
                s3_key = f"/SIGNED_PFA/{year_month_day}/{application_uid}/{filename}"
            else:
                s3_key = f"DOCUMENTS/{year_month_day}/{application_uid}/{filename}"
                                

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
        """
        Updates the metadata of a replaced file in the database.

        This method logs the update operation and delegates the actual update
        to the repository layer. It is typically used after a file in S3 has 
        been replaced, ensuring that the corresponding database record is 
        updated with the new metadata (e.g., URL, file name, or timestamps).

        Args:
            file_id (int):
                The unique identifier of the file record to update.
            payload_data (dict):
                A dictionary containing the fields and values to update in the file record.
                Example:
                    {
                        "url": "https://bucket-name.s3.amazonaws.com/updated_file.pdf",
                        "updated_at": "2025-10-06T12:34:56Z"
                    }

        Returns:
            Any:
                The result returned by the repository’s `update_replace_file` method,
                which may include the updated record or a success indicator.
        """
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
        Replaces a file stored in S3 and updates its corresponding record in the database.

        This method performs two main actions:
        1. Uploads and replaces the file in the appropriate S3 folder, based on the
            `file_category` (e.g., "PFA", "Signed PFA", or "DOCUMENTS").
        2. Updates the related file record in the database with the new file metadata
            such as name, type, and S3 key.

        Args:
            file (UploadFile):
                The new file object to upload and replace in S3.
            file_id (str):
                The unique identifier of the file record in the database to update.
            application_uid (str):
                The unique application identifier associated with the file.
            file_category (str):
                The category of the file (e.g., "PFA", "Signed PFA", "DOCUMENTS").
            filename (str):
                The original file name used to construct the S3 object key.
            content_type (str):
                The MIME type of the uploaded file (e.g., "application/pdf", "image/png").

        Returns:
            dict:
                A dictionary containing either:
                - The updated file record information (on success), or
                - An error message if the operation fails during the S3 upload or
                    database update. 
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
        """
        Deletes an application file record from the database.

        This method logs the delete operation and delegates the actual deletion
        process to the repository layer, which handles the database interaction.

        Args:
            file_id (int):
                The unique identifier of the file record to be deleted.

        Returns:
            dict or Any:
                The result returned by the repository after performing the deletion.
                This may include confirmation of the deleted record or a success message,
                depending on the repository implementation.
        
        """
        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE_SERVICE,
            extra={"file_id": file_id}
        )
               
        return self.repository.delete_application_file(file_id)
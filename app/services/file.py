from fastapi import UploadFile
import requests
from datetime import datetime, timezone
from io import BytesIO

from app.utils.aws import upload_to_s3, get_from_s3, _upload_to_s3_core
from app.core.log import logger


class FileService:
    
    def __init__(self):
        self = self

    async def upload_file(self, file: UploadFile):
        """
        Upload a file to S3, with special handling for FinanceAgreement files.
        """
        try:
            # Check if this is a FinanceAgreement file
            if file.filename.startswith("FinanceAgreement_"):
                # Try to extract quote_uid from filename (format: FinanceAgreement_qt_XXXXX_signed.pdf)
                parts = file.filename.split('_')
                if len(parts) >= 3 and parts[1] == "qt":
                    quote_uid = parts[2]  # Get the quote UID part
                    # Generate S3 key using organized structure
                    current_date = datetime.now(timezone.utc)
                    s3_key = f"SIGNED_PFA/{current_date.year}/{current_date.month:02d}/{current_date.day:02d}/{file.filename}"
                    
                    # Read file content
                    contents = await file.read()
                    file_obj = BytesIO(contents)
                    
                    # Upload using core function with proper S3 key
                    _upload_to_s3_core(file_obj, s3_key)
                    logger.info(f"Uploaded FinanceAgreement to organized structure: {s3_key}")
                    return {
                        "message": f"Successfully uploaded {file.filename} to organized structure",
                        "fileName": s3_key
                    }
            
            # For non-FinanceAgreement files or if FinanceAgreement format is invalid
            response_upload = await upload_to_s3(file)
            return response_upload
        except Exception as e:
            logger.error(f"Error uploading file: {str(e)}")
            raise e
    
    async def get_file(self, file_name):
        # Get file from S3
        file = await get_from_s3(file_name)
        return file
    
    async def get_file_from_url(self, url, local_filename):
        with requests.get(url, stream=True) as r:
            r.raise_for_status()
            with open(local_filename, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    f.write(chunk)
        return local_filename
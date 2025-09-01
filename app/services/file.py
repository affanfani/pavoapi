from fastapi import UploadFile
import requests

from app.utils.aws import upload_to_s3, get_from_s3


class FileService:
    
    def __init__(self):
        self = self

    async def upload_file(self, file: UploadFile, entity_type: str = None, entity_id: str = None, file_type: str = None):
        
        response_upload = await upload_to_s3(file, entity_type, entity_id, file_type)

        return response_upload
    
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
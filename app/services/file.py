from fastapi import UploadFile
import requests
import os
from datetime import datetime

from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.utils.aws import upload_to_s3, get_from_s3
from app.utils.exceptions import PassthroughException
from app.utils.airtable import AirTable
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack

from app.db.database import SessionLocal
from app.models.referrals import Referral

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class FileService:
    
    def __init__(self):
        self = self

    async def upload_file(self, file: UploadFile):
        
        response_upload = await upload_to_s3(file)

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
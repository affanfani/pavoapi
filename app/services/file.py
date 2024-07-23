from fastapi import UploadFile
import requests
import os
from datetime import datetime

from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.utils.aws import upload_to_s3
from app.utils.exceptions import PassthroughException
from app.utils.airtable import AirTable
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack

from app.db.database import SessionLocalPortal
from app.models.referrals import Referral

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class FileService:
    
    def __init__(self):
        self = self

    async def upload_file(self, file: UploadFile):
        
        response_upload = await upload_to_s3(file)

        return response_upload
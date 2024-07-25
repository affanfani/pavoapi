from fastapi import UploadFile
import requests
import os
from datetime import datetime

from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.schemas.signature import SignatureRequestDTO

from app.utils.exceptions import PassthroughException
from app.utils.airtable import AirTable
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack

from app.db.database import SessionLocal
from app.models.signatures import Signature

from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

class SignatureService:
    
    def __init__(self, db: Session):
        self.db = db

    async def add_signature(self, signature: SignatureRequestDTO):
        
        print("Adding signature")
        print(f"Signature: {signature}")
        print(f"Email: {signature.email}")
        print(f"Application UID: {signature.application_uid}")
        print(f"Signature File: {signature.signature_file_name}")
        if signature.email is None and signature.application_uid is None:
            raise PassthroughException(detail="Email or Application UID is required")
        
        if signature.email is not None and signature.application_uid is not None:
            raise PassthroughException(detail="Email and Application UID cannot be used together")
        
        print("Checking if signature exists")
        if signature.email is not None:
            signature_record = self.db.query(Signature).filter(Signature.email == signature.email).first()
            print(f"Signature: {signature_record}")
            if signature_record is None:
                signature_data = {
                    "email": signature.email,
                    "signature_file": signature.signature_file_name
                }
                new_signature = Signature(**signature_data)
                self.db.add(new_signature)
                self.db.commit()
            else:
                signature_record.signature_file = signature.signature_file_name
                self.db.commit()
        elif signature.application_uid is not None: 
            signature_record = self.db.query(Signature).filter(Signature.application_uid == signature.application_uid).first()
            if signature_record is None:
                signature_data = {
                    "application_uid": signature.application_uid,
                    "signature_file": signature.signature_file_name
                }
                new_signature = Signature(**signature_data)
                self.db.add(new_signature)
                self.db.commit()
            else:
                signature_record.signature_file = signature.signature_file_name
                self.db.commit()
import requests, os, json, fitz
from datetime import datetime, timedelta
from types import SimpleNamespace
from PIL import Image
from decimal import Decimal


from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.claims import Claim
from app.models.users import User
from app.schemas.claims import ClaimRequestDTO

from app.services.auth import AuthService

from app.utils.exceptions import PassthroughException
from app.utils.aws import download_from_s3, upload_file

class ClaimService:
    
    def __init__(self, db: Session = None):
        self.db = db
    
    # ==============================================================================
    # Create a Claim
    # ==============================================================================
    
    def create(self, claim: ClaimRequestDTO, session_data):

        print("session_data: ", session_data)
        email = session_data.email

        user = self.db.query(User).filter(User.email == email).first()
        
        claim_data = {
            "user_id": user.id,
            "carrier_name": claim.carrier_name,
            "carrier_website": claim.carrier_website,
            "carrier_address": claim.carrier_address,
            "carrier_city": claim.carrier_city,
            "carrier_state": claim.carrier_state,
            "carrier_zip": claim.carrier_zip,
            "carrier_rep_name": claim.carrier_rep_name,
            "carrier_rep_email": claim.carrier_rep_email,
            "carrier_approval": claim.carrier_approval,
            "insured_name": claim.insured_name,
            "insured_pol_number": claim.insured_pol_number,
            "insured_address": claim.insured_address,
            "insured_city": claim.insured_city,
            "insured_state": claim.insured_state,
            "insured_zip": claim.insured_zip,
            "insured_pol_effective_date": claim.insured_pol_effective_date,
            "insured_pol_expiration_date": claim.insured_pol_expiration_date,
            "insured_email": claim.insured_email,
            "insured_phone": claim.insured_phone,
            "coverage_type": claim.coverage_type,
            "coverage_type_payment": claim.coverage_type_payment,
            "coverage_type_sublimit": claim.coverage_type_sublimit,
            "payment_name": claim.payment_name,
            "payment_address": claim.payment_address,
            "payment_city": claim.payment_city,
            "payment_state": claim.payment_state,
            "payment_zip": claim.payment_zip,
            "payment_email": claim.payment_email,
            "payment_phone": claim.payment_phone,
            "payment_relationship": claim.payment_relationship,
            "payment_number": claim.payment_number,
            "payment_add_paymnets": claim.payment_add_paymnets,
            "payment_release": claim.payment_release,
            "payment_docs_completed": claim.payment_docs_completed,
            "claim_number": claim.claim_number,
            "claim_tpa": claim.claim_tpa,
            "claim_adjuster": claim.claim_adjuster,
            "claim_adjuster_email": claim.claim_adjuster_email,
            "claim_date_time": claim.claim_date_time,
            "claim_address": claim.claim_address,
            "claim_city": claim.claim_city,
            "claim_state": claim.claim_state,
            "claim_zip": claim.claim_zip,
            "claim_description": claim.claim_description,
            "payment_method": claim.payment_method,
            "payment_id": claim.payment_id,
            "payment_date": claim.payment_date,
            "payment_amount": claim.payment_amount,
            "payment_from_name": claim.payment_from_name,
            "payment_memo": claim.payment_memo,
            "signature_file": claim.signature_file
        }

        # create claim record
        new_claim = Claim(**claim_data)
        self.db.add(new_claim)
        self.db.flush()
        self.db.commit()
        
        return claim_data

    # ==============================================================================
    # Get all claims
    # ==============================================================================
    
    def list_claims(self, offset: int = 0, limit: int = 100, count: bool = False, search: str ="", session_data = None):
        
        email = session_data.email

        user = self.db.query(User).filter(User.email == email).first()
        
        claims = self.db.query(Claim).filter(Claim.user_id == user.id).offset(offset).limit(limit).all()
        
        return claims
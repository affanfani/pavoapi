import stytch
import os

from datetime import datetime, timezone

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException

from app.db.database import SessionLocalPortal
from app.models.referrals import Referral

class AuthService:
    
    def __init__(self):
        print("AuthService initialized")
        print(f"ENV: {os.getenv('ENV')}")
        print(f"STYTCH_PROJECT_ID: {os.getenv('STYTCH_PROJECT_ID')}")
        print(f"STYTCH_SECRET: {os.getenv('STYTCH_SECRET')}")
        
        self.client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "prod" else "test",
        )

    def login(self, login: LoginRequestDTO = None):
        if login.email is None:
            # If email is not provided, raise BadRequestException
            raise BadRequestException("Email is required")
        else: 
            # check if referral is part of the login request
            if login.referral is not None:
                print(f"Referral: {login.referral}")
                db_session = SessionLocalPortal()
                # If referral is provided, add it to the database
                print(f"In session")
                existing_referral = db_session.query(Referral).filter(Referral.email == login.email, Referral.referral_code == login.referral).first()

                print(f"Existing Referral: {existing_referral}")

                if existing_referral:
                    existing_referral.email = login.email
                    existing_referral.referral_code = login.referral
                    existing_referral.updated_at = datetime.now(timezone.utc)

                else:
                    new_referral = Referral(
                        referral_code=login.referral, 
                        email=login.email
                    )              
                    
                    db_session.add(new_referral)
                
                db_session.commit()
                db_session.close()
            
            # If email is provided, generate magic link through Stytch
            self.client.magic_links.email.login_or_create(
                email=login.email,
                login_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
                signup_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
            )

    def gettoken(self, token: TokenRequestDTO = None):
        
        if token.token is None:
            # If token is not provided, raise BadRequestException
            raise BadRequestException("Token is required")
        else: 
            # If token is provided, retrieve session token through Stytch
            resp = self.client.magic_links.authenticate(
                token=token.token,
                session_duration_minutes=240
            )
        
        return TokenResponseDTO(
            session_token=resp.session_token
        )
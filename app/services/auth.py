import stytch
import os

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException

class AuthService:
    
    def __init__(self):
        print("AuthService initialized")
        print(f"ENV: {os.getenv('ENV')}")
        print(f"STYTCH_PROJECT_ID: {os.getenv('STYTCH_PROJECT_ID')}")
        print(f"STYTCH_SECRET: {os.getenv('STYTCH_SECRET')}")
        
        self.client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "PROD" else "test",
        )

    def login(self, login: LoginRequestDTO = None):
        if login.email is None:
            # If email is not provided, raise BadRequestException
            raise BadRequestException("Email is required")
        else: 
            # If email is provided, generate magic link through Stytch
            self.client.magic_links.email.login_or_create(
                email=login.email,
                login_magic_link_url=os.environ.get("PORTAL_URL")+"/auth/magiclink",
                signup_magic_link_url=os.environ.get("PORTAL_URL")+"/auth/magiclink",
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
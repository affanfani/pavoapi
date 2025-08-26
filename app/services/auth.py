import stytch
import os

from datetime import datetime, timezone, timedelta

from sqlalchemy import text
from fastapi import Response


from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException
from app.utils.slack import Slack
from app.models.referrals import Referral

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.log import logger



COOKIE_DOMAIN = os.getenv("COOKIE_DOMAIN", ".pavoinsure.com") 
IS_PROD = os.getenv("ENV") == "prod"

class AuthService:
    
    def __init__(self):
        """Initialize the AuthService with Stytch client."""
        
        self.client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "prod" else "test",
        )
    def set_cookie(self, response: Response, name: str, value: str, hours: int = 4):
        """Set a cookie in the response with secure attributes.
        Args:
            response (Response): The FastAPI response object.
            name (str): The name of the cookie.
            value (str): The value of the cookie.
            hours (int, optional): The number of hours until the cookie expires. Defaults to 4 hours.
        """
        if not value:
            return
        response.set_cookie(
            key=name,
            value=value,
            domain=(COOKIE_DOMAIN if IS_PROD else None),  
            httponly=True,
            secure=(True if IS_PROD else False),      
            samesite="Lax",
            path="/",
            max_age=int(timedelta(hours=hours).total_seconds()),
        )

    def clear_sso_cookies(self, response: Response):
        """Clear SSO-related cookies from the response.
        Args:
            response (Response): The FastAPI response object.
        """
        for k in ("pavo_sso_jwt", "pavo_sso_tok"):
            response.delete_cookie(key=k, domain=COOKIE_DOMAIN, path="/")

    def login(self, login: LoginRequestDTO = None):
        if login.email is None:
            # If email is not provided, raise BadRequestException
            raise BadRequestException("Email is required")
        else: 
            slack_util = Slack()
            slack_message = f"New portal Login: {login.email}"
            slack_util.send_message(slack_message, "#portal-login")
            
            db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
            engine = create_engine(db_url)
            Session = sessionmaker(bind=engine)
            db_session = Session()
            
            # check if referral is part of the login request
            if login.referral is not None:
                # If referral is provided, add it to the database
                
                sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email AND referral_code = :referral")
                existing_referral = db_session.execute(sql_text, {"email": login.email, "referral": login.referral}).fetchone()

                #existing_referral = db_session.query(Referral).filter(Referral.email == login.email, Referral.referral_code == login.referral).first()


                if existing_referral:
                    update_text = text("UPDATE portal.referrals SET updated_at = :updated_at WHERE referral_id = :referral_id")
                    db_session.execute(update_text, {"updated_at": datetime.now(timezone.utc), "referral_id": existing_referral.referral_id})
                else:
                    insert_text = text("INSERT INTO portal.referrals (email, referral_code, created_at) VALUES (:email, :referral, :created_at)")
                    db_session.execute(insert_text, {"email": login.email, "referral": login.referral, "created_at": datetime.now(timezone.utc)})
                    slack_util = Slack()
                    slack_util.send_message(f"New partner signup: {login.email} - {login.referral}")
                
                db_session.commit()
                db_session.close()
            
            # If email is provided, generate magic link through Stytch
            self.client.magic_links.email.login_or_create(
                email=login.email,
                login_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
                signup_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
            )

    def gettoken(self, token: TokenRequestDTO, response: Response):

        ### hace el login con magic link y google auth 
        
        if token.token is None:
            # If token is not provided, raise BadRequestException
            raise BadRequestException("Token is required")
        else:
            # If token is provided, retrieve session token through Stytch
            logger.info(f"google auth")
            # If tokenType is google
            if token.tokenType == "oauth":
                resp = self.client.oauth.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
                slack_util = Slack()
                slack_message = f"New portal Login (SSO): {resp.user.emails[0].email}"
                slack_util.send_message(slack_message, "#portal-login")
            # Else do magic link
            else:
                resp = self.client.magic_links.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
        if response is not None:
            self.set_cookie(response, "pavo_sso_jwt", resp.session_jwt)   # default 4h
            self.set_cookie(response, "pavo_sso_tok", resp.session_token) # opcional

        return TokenResponseDTO(session_token=resp.session_token)
    
    def is_admin(self, broker_email: str):
        # Check if the user is an admin
        db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        db_session = Session()
        
        sql_text = text(
            """
            SELECT ur.role_id 
            FROM portal.user_roles as ur 
            INNER JOIN portal.users as u ON u.id = ur.user_id
            WHERE u.email = :email 
            AND ur.role_id = 2
            """
        )
        has_admin_role = db_session.execute(sql_text, {"email": broker_email}).fetchone()

        print(f"Admin Role: {has_admin_role}")
        
        return True if has_admin_role else False
import stytch
import os

from datetime import datetime, timezone
from sqlalchemy import text

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException
from app.utils.slack import Slack
from app.models.referrals import Referral

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class AuthService:
    
    def __init__(self):
        print("AuthService initialized")
        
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
            slack_util = Slack()
            slack_message = f"New portal Login: {login.email}"
            slack_util.send_message(slack_message, "#portal-login")
            
            db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
            engine = create_engine(db_url)
            Session = sessionmaker(bind=engine)
            db_session = Session()
            
            # check if referral is part of the login request
            if login.referral is not None:
                print(f"Referral: {login.referral}")
                # If referral is provided, add it to the database
                print(f"In session")
                
                sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email AND referral_code = :referral")
                existing_referral = db_session.execute(sql_text, {"email": login.email, "referral": login.referral}).fetchone()

                #existing_referral = db_session.query(Referral).filter(Referral.email == login.email, Referral.referral_code == login.referral).first()

                print(f"Existing Referral: {existing_referral}")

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

    def gettoken(self, token: TokenRequestDTO = None):
        print(f"gettoken called with token: {token}")
        
        if token is None or token.token is None:
            # If token is not provided, raise BadRequestException
            print("Token is missing in request")
            raise BadRequestException("Token is required")
        
        try:
            print(f"Token type: {token.tokenType}, Token value: {token.token[:20] if token.token else 'None'}...")
            
            # If tokenType is google
            if token.tokenType == "oauth":
                print("Authenticating with OAuth")
                resp = self.client.oauth.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
                slack_util = Slack()
                slack_message = f"New portal Login (SSO): {resp.user.emails[0].email}"
                slack_util.send_message(slack_message, "#portal-login")
            # Else do magic link
            else:
                print("Authenticating with Magic Link")
                resp = self.client.magic_links.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
            
            print(f"Authentication successful, returning session token")
            return TokenResponseDTO(
                session_token=resp.session_token
            )
        except Exception as e:
            print(f"Error in gettoken: {str(e)}")
            print(f"Error type: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            raise
    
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
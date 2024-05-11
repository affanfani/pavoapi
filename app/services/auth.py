import stytch
import os

from datetime import datetime, timezone
from sqlalchemy import text

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException

from app.db.database import SessionLocalPortal
from app.models.referrals import Referral

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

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
            # Construct the database URL
            db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
            # Create the engine
            engine = create_engine(db_url)
            # create the session
            Session = sessionmaker(bind=engine)
            session = Session()
            session = SessionLocalPortal()
            # Log successful connection
            print("Database connection established successfully! YAY!")
            # Select record
            sql = text("SELECT * FROM portal.referrals")
            with engine.connect() as connection:
                result = connection.execute(sql).fetchall()
                print("Query executed")
                for row in result:
                    print(row)
            results = session.execute(sql).fetchall()
            print("Session query executed")
            for row in results:
                print(row)
            session.commit()
            
            return
            # check if referral is part of the login request
            if login.referral is not None:
                print(f"Referral: {login.referral}")
                #with enginePortal.connect() as db_session:
                db_session = SessionLocalPortal()
                # If referral is provided, add it to the database
                print(f"In session")
                sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email AND referral_code = :referral")
                existing_referral = db_session.execute(sql_text, {"email": login.email, "referral": login.referral}).fetchone()

                #existing_referral = db_session.query(Referral).filter(Referral.email == login.email, Referral.referral_code == login.referral).first()

                print(f"Existing Referral: {existing_referral}")

                if existing_referral:
                    update_text = text("UPDATE portal.referrals SET updated_at = :updated_at WHERE referral_id = :referral_id")
                    db_session.execute(update_text, {"updated_at": datetime.now(timezone.utc), "referral_id": existing_referral.referral_id})
                    
                    #existing_referral.updated_at = datetime.now(timezone.utc)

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
import stytch
import os

from datetime import datetime, timezone
from sqlalchemy import text

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException, NotFoundException
from app.utils.slack import Slack
from app.utils.airtable import AirTable

from app.models.referrals import Referral
from app.models.users import User
from app.models.user_roles import UserRole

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
        
        if token.token is None:
            # If token is not provided, raise BadRequestException
            raise BadRequestException("Token is required")
        else:
            # If token is provided, retrieve session token through Stytch
            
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
        
        return TokenResponseDTO(
            session_token=resp.session_token
        )
    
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
    


    def is_insured(self, insured_email: str):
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
            AND ur.role_id = 6
            """
        )
        has_insured_role = db_session.execute(sql_text, {"email": insured_email}).fetchone()

        
        return True if has_insured_role else False
    

    def logininsured(self, login: LoginRequestDTO = None):
        if login.email is None:
            # If email is not provided, raise BadRequestException
            raise BadRequestException("Email is required")
        else: 
            #connecting to db
            db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
            engine = create_engine(db_url)
            Session = sessionmaker(bind=engine)
            db_session = Session()

            #query to check email in users table
            sql_text = text("SELECT id FROM portal.users WHERE email = :email")
            existing_user_portal = db_session.execute(sql_text, {"email": login.email}).fetchone()

            #checking if the user is ensured with the provided email
            role_is_insured= self.is_insured(login.email)
            
            if existing_user_portal is not None and role_is_insured:
                #inUsers isinsured
                #generate magic link through Stytch
                self.client.magic_links.email.login_or_create(
                email=login.email,
                login_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
                signup_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",)   
                db_session.commit()
                db_session.close()
                return True
           
            else:
                sql_text = text("""
                    SELECT a.*
                    FROM phoenix.contacts c
                    JOIN phoenix.insureds i ON c.contact_uid = i.contact_uid
                    JOIN phoenix.applications a ON i.insured_uid = a.insured_uid
                    WHERE c.email = :email
                """)
                existing_user_phoenix = db_session.execute(sql_text, {"email": login.email}).fetchone()
                # if the application found with repect to insured email
                if existing_user_phoenix is not None:
                    # Found in the phoenix.applications table, retrieve the insured_uid
                    insured_uid = existing_user_phoenix[7]

                    # Query to get the name from the insured table
                    sql_text = text("SELECT name FROM phoenix.insureds WHERE insured_uid = :insured_uid")
                    insured_data = db_session.execute(sql_text, {"insured_uid": insured_uid}).fetchone()

                    if insured_data:
                        # Create a new user record in the users table
                        new_user = User(
                            email=login.email,
                            name=insured_data[0],
                        )
                        db_session.add(new_user)
                        db_session.commit()

                        new_user_role = UserRole(
                            user_id=new_user.id,
                            role_id=6  
                        )
                        db_session.add(new_user_role)
                        db_session.commit()


                    #sending the stytch magic link
                    self.client.magic_links.email.login_or_create(
                    email=login.email,
                    login_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
                    signup_magic_link_url=os.environ.get("PORTAL_URL")+"auth/magiclink",
                    
                    )
                    db_session.commit()
                    db_session.close()
                    return True
                else:
                    #not a valid user: niether in phoenix.applications table nor in portal.users table
                    db_session.commit()
                    db_session.close()
                    return False
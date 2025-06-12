import stytch
import os

from sqlalchemy import text
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO, TokenResponseDTO
from app.utils.exceptions import BadRequestException
from app.utils.slack import Slack
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN

class AdminAuthService:
    
    def __init__(self):
        print("dashboard AuthService initialized")
        print("STYTCH_PROJECT_ID: ", os.environ.get("STYTCH_PROJECT_ID"))
        print("STYTCH_SECRET: ", os.environ.get("STYTCH_SECRET"))
        print("ENV: ", os.getenv("ENV"))
        
        self.client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "prod" else "test",
        )

    def admin_login(self, login: LoginRequestDTO = None):
        if login.email is None:
            raise BadRequestException("Email is required")
        
        db_url = f"mysql+mysqldb://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        db_session = Session()
        query = text("""
                    SELECT 1
                    FROM users
                    INNER JOIN user_roles ON user_roles.user_id = users.id
                    WHERE users.email = :email
                    AND user_roles.role_id = :role_id
                    LIMIT 1;
                """)
        
        result = db_session.execute(query, {'email': login.email, 'role_id': ADMIN}).fetchone()
        print("executed......", result)
        # Check if the user is an admin
        if result: 
            print("----> admin role found")
            # Generate magic link through Stytch for dashboard access
            print("----> generating magic link")
            print("----> login.email: ", login.email)
            
            # Get the dashboard URL from environment variables
            dashboard_url = os.environ.get("ADMIN_DASHBOARD_URL")
            if not dashboard_url:
                raise BadRequestException("ADMIN_DASHBOARD_URL environment variable is not set")
            
            # Ensure the URL ends with a slash
            if not dashboard_url.endswith('/'):
                dashboard_url += '/'
                
            print("----> ADMIN_DASHBOARD_URL: ", dashboard_url)
            
            # Construct the magic link URL
            magic_link_url = f"{dashboard_url}auth/magiclink"
            print("----> Magic Link URL: ", magic_link_url)
            
            response = self.client.magic_links.email.login_or_create(
                email=login.email,
                login_magic_link_url=magic_link_url,
                signup_magic_link_url=magic_link_url
            )
            print("---> response: ", response)
        
        else:
            raise UnauthorizedException("Access denied. Admins only.")

    def gettoken(self, token: TokenRequestDTO = None):
        
        if token.token is None:
            # If token is not provided, raise BadRequestException
            raise UnauthorizedException("Token is required")
        else:
            # If token is provided, retrieve session token through Stytch
            
            # If tokenType is google
            if token.tokenType == "oauth":
                resp = self.client.oauth.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
            # Else do magic link
            else:
                resp = self.client.magic_links.authenticate(
                    token=token.token,
                    session_duration_minutes=240
                )
        
        return TokenResponseDTO(
            session_token=resp.session_token
        )

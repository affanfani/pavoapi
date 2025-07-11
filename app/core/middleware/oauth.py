from datetime import datetime, timezone
from types import SimpleNamespace
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import joinedload
from sqlalchemy import or_
import stytch
import os

from app.db.database import session_scope_context
from app.models.user_tokens import UserToken
from app.models.users import User
from app.models.user_roles import UserRole
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN, AGENCY_ADMIN
from app.constants import constants


# We use this to extract the token from the request
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class OAuthMiddleware:
    def __init__(self, role_to_check=ADMIN):
        self = self
        self.role_to_check = role_to_check

    async def __call__(self, token: str = Depends(oauth2_scheme)):
        
        with session_scope_context() as db_session:
            # Check if token exists in database
            user_token = (
                db_session.query(UserToken)
                .filter(UserToken.token == token)
                .options(
                    joinedload(UserToken.user)
                )
                .order_by(UserToken.expires_at.desc())
                .first()
            )

            print(f"User Token: {user_token}")
            if not user_token:
                auth_token = self.check_stytch(token)

                user = (
                    db_session.query(User)
                    .filter(User.email == auth_token["email"])
                    .first()
                )
                if user is not None:
                    user_token = UserToken(
                        user_id=user.id,
                        token=token,
                        expires_at=auth_token["expires_at"],
                    )
                    db_session.add(user_token)
                    db_session.commit()
            else:
                if user_token.expires_at.tzinfo is None:
                    user_token.expires_at = user_token.expires_at.replace(tzinfo=timezone.utc)
                
                if user_token.expires_at < datetime.now(timezone.utc):
                    auth_token = self.check_stytch(token)
                    
                    user_token = UserToken(
                        user_id=user_token.user_id,
                        token=token,
                        expires_at=auth_token["expires_at"],
                    )
                    db_session.add(user_token)
                    db_session.commit()
                else:
                    auth_token = {
                        "token": user_token.token,
                        "user_id": user_token.user_id,
                        "expires_at": user_token.expires_at,
                        "email": user_token.user.email,
                    }

            if user_token:        
                # Check if the user has an admin role
                user_roles = (
                    db_session.query(UserRole)
                    .filter(
                        UserRole.user_id == user_token.user_id,
                        or_(
                            UserRole.deleted_at == None,
                            UserRole.deleted_at == '0000-00-00 00:00:00'
                        )
                    )
                    .all()
                )
                
                active_role_ids = [role.role_id for role in user_roles]
                if ADMIN in active_role_ids:
                    user_role = constants.ROLE_ADMIN
                elif AGENCY_ADMIN in active_role_ids:
                    user_role = constants.ROLE_AGENCY_ADMIN
                elif active_role_ids:
                    user_role = constants.ROLE_AGENCY_MEMBER
                else:
                    user_role = constants.NO_ROLE
                    
                auth_token["roles"] = active_role_ids
                auth_token["user_role"] = user_role
                
            
            return SimpleNamespace(**auth_token)
        
    def check_stytch(self, token: str):
        print(f"Checking Stytch for token: {token}")
        print(f"Stytch Project ID: {os.environ.get('STYTCH_PROJECT_ID')}")
        print(f"Stytch Secret: {os.environ.get('STYTCH_SECRET')}")
        print(f"ENV: {os.getenv('ENV')}")
        
        client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "prod" else "test",
        )
        
        try:
            resp = client.sessions.authenticate(
                session_token=token
            )
            print(f"Stytch Response: {resp}")
        except Exception as e:
            raise UnauthorizedException("Authentication failed")
        # Check if the user authenticated with Google
        if resp.session.authentication_factors[0].google_oauth_factor is not None:
            token = resp.session_token
            expires_at = resp.session.expires_at
            email = resp.user.emails[0].email
        # else, the user authenticated with email 
        else:
            token = resp.session_token
            expires_at = resp.session.expires_at
            email = resp.session.authentication_factors[0].email_factor.email_address
        
        return {
            "token": token,
            "expires_at": expires_at,
            "email": email,
        }


oauth_middleware = OAuthMiddleware()
agency_admin_middleware = OAuthMiddleware(role_to_check=AGENCY_ADMIN)
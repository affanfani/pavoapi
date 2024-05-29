from types import SimpleNamespace

import stytch
import os

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer

from app.utils.exceptions import UnauthorizedException

# We use this to extract the token from the request
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

class OAuthMiddleware:
    def __init__(self):
        self = self

    async def __call__(self, token: str = Depends(oauth2_scheme)):
        
        client = stytch.Client(
            project_id=os.environ.get("STYTCH_PROJECT_ID"),
            secret=os.environ.get("STYTCH_SECRET"),
            environment="live" if os.getenv("ENV") == "prod" else "test",
        )
        
        try:
            resp = client.sessions.authenticate(
                session_token=token
            )
        except Exception as e:
            raise UnauthorizedException("Authentication failed")
        
        # Check if the user authenticated with Google
        if resp.session.authentication_factors[0].google_oauth_factor is not None:
            auth_token = {
                "token": resp.session_token,
                "expires_at": resp.session.expires_at,
                "email": resp.user.emails[0].email,
            }
        # else, the user authenticated with email 
        else:
            auth_token = {
                "token": resp.session_token,
                "expires_at": resp.session.expires_at,
                "email": resp.session.authentication_factors[0].email_factor.email_address,
            }
        
        return SimpleNamespace(**auth_token)

oauth_middleware = OAuthMiddleware()
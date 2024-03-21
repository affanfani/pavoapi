import requests

from app.schemas.user import AuthRequestDTO, AuthResponseDTO

from app.utils.exceptions import BadRequestException


class UserService:
    
    def __init__(self, user: AuthRequestDTO = None):
        # Initialize the service with database session
        self.user = user

    def authenticate(self) -> AuthResponseDTO:
        
        if self.user.token is None:
            # If token is not provided, generate Magic Link through Stytch
            pass
        else: 
            # If token is provided, verify token through Stytch
            pass
        
        return AuthResponseDTO(
            is_authenticated=True,
            is_approved=False,
            account_exists=False,
        )
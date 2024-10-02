from typing import Optional
from .base import BaseDTO

# REQUEST SCHEMAS
# ===================================================================================================

class LoginRequestDTO(BaseDTO):
    email: str
    referral: Optional[str] = None

class TokenRequestDTO(BaseDTO):
    token: str
    tokenType: str

# RESPONSE SCHEMAS
# ===================================================================================================
    
class TokenResponseDTO(BaseDTO):
    session_token: str

# Admin RESPONSE SCHEMAS
# ===================================================================================================
class adminLoginRequestDTO(BaseDTO):
    email: str
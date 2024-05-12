from typing import Optional
from .base import BaseDTO

# REQUEST SCHEMAS
# ===================================================================================================

class LoginRequestDTO(BaseDTO):
    email: str
    referral: Optional[str] = None

class TokenRequestDTO(BaseDTO):
    token: str

# RESPONSE SCHEMAS
# ===================================================================================================
    
class TokenResponseDTO(BaseDTO):
    session_token: str

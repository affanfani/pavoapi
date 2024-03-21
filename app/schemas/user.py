from typing import Optional
from .base import BaseDTO

# REQUEST SCHEMAS
# ===================================================================================================

class AuthRequestDTO(BaseDTO):
    email: str
    token: Optional[str]


# RESPONSE SCHEMAS
# ===================================================================================================
    
class AuthResponseDTO(BaseDTO):
    is_authenticated: bool
    is_approved: bool
    account_exists: bool
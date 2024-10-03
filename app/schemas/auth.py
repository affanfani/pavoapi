from typing import Optional
from .base import BaseDTO
from pydantic import field_validator
from app.utils.validators import validate_email

# REQUEST SCHEMAS
# ===================================================================================================

class LoginRequestDTO(BaseDTO):
    email: str
    referral: Optional[str] = None
    
    @field_validator("email")
    def validate_email(cls, v):
        return check_email(v, "email")
    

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
    
    @field_validator("email")
    def validate_email(cls, v):
        return check_email(v, "email")
    
    
def check_email(
        v: str, field_name: str
    ) -> str:
        if v is None:
            return v
        v = v.lower()
        if not validate_email(v):
            raise ValueError(f"Invalid email address for field {field_name}")
        return v
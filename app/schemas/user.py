from typing import Optional
from .base import BaseDTO
from pydantic import BaseModel

# RESPONSE SCHEMAS
# ===================================================================================================
    
class UserResponseDTO(BaseDTO):
    userId: Optional[int] = 0
    name: Optional[str] = ""
    email: str
    agencyUid: Optional[str] = ""
    signatureFile: Optional[str] = ""

class UserAgencyResponseDTO(BaseDTO):
    id: int
    name: str
    email: str
    role: int
    
class UserUpdateRequestDTO(BaseModel):
    user_name: str
    user_email: str
    role_id: int
    user_status: bool
    agency_id: int
from typing import Optional
from .base import BaseDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class UserResponseDTO(BaseDTO):
    userId: Optional[int] = 0
    name: Optional[str] = ""
    email: str
    agencyUid: Optional[str] = ""
    applicationUid: Optional[str]= ""
    signatureFile: Optional[str] = ""

class UserAgencyResponseDTO(BaseDTO):
    id: int
    name: str
    email: str
    role: int
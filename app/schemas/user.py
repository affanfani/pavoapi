from typing import Optional
from .base import BaseDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class UserResponseDTO(BaseDTO):
    userId: Optional[int] = 0
    name: Optional[str] = ""
    email: str
    agencyUid: Optional[str] = ""
    signatureFile: Optional[str] = ""
    agency_feature_flag: Optional[str] = ""
    agency_feature_status: Optional[int] = 0

class UserAgencyResponseDTO(BaseDTO):
    id: int
    name: str
    email: str
    role: int
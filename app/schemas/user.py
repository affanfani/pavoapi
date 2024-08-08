from typing import Optional
from .base import BaseDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class UserResponseDTO(BaseDTO):
    name: Optional[str] = ""
    email: str
    agencyUid: Optional[str] = ""
    signatureFile: Optional[str] = ""
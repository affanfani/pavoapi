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
    agency_feature_flag: Optional[str] = ""
    agency_feature_status: Optional[int] = 0

class UserAgencyResponseDTO(BaseDTO):
    id: int
    name: str
    email: str
    role: int
    
class UserCreateRequestDTO(BaseModel):
    name: str
    email: str
    role_id: int
    deleted_at: Optional[str] = None
    agency_id: int
    
class UserUpdateRequestDTO(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    role_id: Optional[int] = None
    agency_id: Optional[int] = None
    deleted_at: Optional[str] = None

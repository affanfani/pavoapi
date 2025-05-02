from typing import Optional
from .base import BaseDTO

from app.schemas.user import UserResponseDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class SessionResponseDTO(BaseDTO):
    is_approved: bool
    is_admin: bool
    account_exists: bool
    user: Optional[UserResponseDTO] = None
    user_role: Optional[str] = None
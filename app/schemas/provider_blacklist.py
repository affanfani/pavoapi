from typing import Optional
from .base import BaseDTO
from pydantic import BaseModel

    
class ProviderBlacklistCreateRequestDTO(BaseModel):
    provider_uid: str
    record_uid: str

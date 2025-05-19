from .base import BaseDTO
from typing import List
from pydantic import BaseModel


class ProviderDTO(BaseDTO):
    uid: str
    name: str
    short_name: str
    reference: str

class IntermediaryDTO(BaseDTO):
    uid: str
    name: str
    providers: List[ProviderDTO]

class IntermediariesResponseDTO(BaseDTO):
    intermediaries: List[IntermediaryDTO]


class IntermediaryApprovalRequestDTO(BaseModel):
    approved: bool    

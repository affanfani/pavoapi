from typing import List, Optional

from pydantic import BaseModel

from .base import BaseDTO
from app.schemas.address import AddressDTO


class ProviderDTO(BaseDTO):
    uid: str
    name: str
    short_name: str
    reference: str

class IntermediaryDTO(BaseDTO):
    uid: str
    name: str
    approved: Optional[bool]
    providers: List[ProviderDTO]

class IntermediariesResponseDTO(BaseDTO):
    intermediaries: List[IntermediaryDTO]

class AdminIntermediaryDTO(BaseDTO):
    name: str
    address: AddressDTO


class IntermediaryApprovalRequestDTO(BaseModel):
    approved: bool    

class IntermediaryRequestDTO(BaseDTO):
    uid: Optional[str] = None
    name: Optional[str] = None
    limit: Optional[int] = 1000
    offset: Optional[int] = 0
    count: Optional[bool] = False
    
class IntermediariersEditRequestDTO(BaseDTO):
    uid: Optional[str] = None
    name: Optional[str] = None
    limit: Optional[int] = 1000
    offset: Optional[int] = 0
    count: Optional[bool] = False
    policy_uids: Optional[List[str]] = None      
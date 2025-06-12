from datetime import datetime
from typing import Optional, List

from pydantic import BaseModel

from .base import BaseDTO
from .intermediaries import ProviderDTO
from app.schemas.address import AddressDTO


class ProviderDTO(BaseDTO):
    uid: str
    name: str
    short_name: str
    reference: str


class CarrierDTO(BaseDTO):
    uid: str
    name: str
    approved: Optional[bool]
    created_at: datetime
    providers: List[ProviderDTO]


class CarriersListResponseDTO(BaseDTO):
    count: int
    carriers: List[CarrierDTO]

class AdminCarrierDTO(BaseDTO):
    insurance_company: str
    address: AddressDTO


class CarrierApprovalRequestDTO(BaseModel):
    approved: bool


class CarrierRequestDTO(BaseDTO):
    uid: Optional[str] = None
    name: Optional[str] = None
    limit: Optional[int] = 1000
    offset: Optional[int] = 0
    count: Optional[bool] = False

class CarriersEditRequestDTO(BaseDTO):
    uid: Optional[str] = None
    name: Optional[str] = None
    limit: Optional[int] = 1000
    offset: Optional[int] = 0
    count: Optional[bool] = False
    policy_uids: Optional[List[str]] = None       

from .base import BaseDTO
from typing import Optional, List
from datetime import datetime
from .intermediaries import ProviderDTO
from pydantic import BaseModel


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


class CarrierApprovalRequestDTO(BaseModel):
    approved: bool


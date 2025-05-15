from .base import BaseDTO
from typing import Optional, List
from datetime import datetime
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
    created_at: datetime
    providers: List[ProviderDTO]


class CarriersListResponseDTO(BaseDTO):
    count: int
    carriers: List[CarrierDTO]

class AdminCarrierDTO(BaseDTO):
    insurance_company: str
    address: AddressDTO

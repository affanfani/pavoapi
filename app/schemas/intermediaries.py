from .base import BaseDTO
from typing import List
from app.schemas.address import AddressDTO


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

class AdminIntermediaryDTO(BaseDTO):
    name: str
    address: AddressDTO

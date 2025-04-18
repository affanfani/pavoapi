from .base import BaseDTO
from typing import List, Optional


class ProviderDTO(BaseDTO):
    uid: str
    name: str
    short_name: str
    reference: str

class IntermediaryDTO(BaseDTO):
    uid: str
    name: str
    approved: Optional[bool] = False
    providers: List[ProviderDTO]

class IntermediariesResponseDTO(BaseDTO):
    intermediaries: List[IntermediaryDTO]

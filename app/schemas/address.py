from typing import Optional
from .base import BaseDTO

class AddressDTO(BaseDTO):
    address1: str
    address2: Optional[str] = None
    city: str
    state: str
    zip: str

class ContactDTO(BaseDTO):
    name: str
    phone: str
    email: str
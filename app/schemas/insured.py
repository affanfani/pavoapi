from .base import BaseDTO
from typing import Optional


class AddressDTO(BaseDTO):
    address_uid: Optional[str] = None
    address1: str
    address2: Optional[str] = None
    city: str
    state: str
    zip: str

class ContactDTO(BaseDTO):
    contact_uid: Optional[str] = None
    name: str
    email: str
    phone: str
    fax: Optional[str] = None
    address: Optional[AddressDTO] = None

class InsuredAddressesDTO(BaseDTO):
    business: AddressDTO
    mailing: Optional[AddressDTO] = None
    risk: Optional[AddressDTO] = None
    risk_matches_business_address: Optional[bool] = None

class InsuredDTO(BaseDTO):
    name: str
    dba: Optional[str] = None
    addresses: InsuredAddressesDTO
    contact: ContactDTO

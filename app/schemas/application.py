from typing import Optional

from pydantic import Field
from .base import BaseDTO

from .address import AddressDTO, ContactDTO

# REQUEST SCHEMAS
# ===================================================================================================

class SendQuotesData(BaseDTO):
    email: str

class InsuredDTO(BaseDTO):
    name: str
    address: AddressDTO
    contact: ContactDTO

class CarrierDTO(BaseDTO):
    uid: str

class PolicyFeeDTO(BaseDTO):
    policyFee: float
    taxStampFee: float
    brokerFee: float

class PolicyDTO(BaseDTO):
    carrier_uid: str = Field(..., alias='carrierUID')
    intermediary_uid: str = Field(..., alias='intermediaryUID')
    policy_number: str
    lob: str
    policy_term: int
    effective_date: str
    expiration_date: Optional[str] = None
    premium: float
    fees: PolicyFeeDTO
    minimum_earned_percent: int
    days_to_cancel: Optional[int] = None
    has_short_rate_terms: bool = False
    has_filings: bool = False
    auditable_policy: bool = False
    custom_guid: str = Field(..., alias='customGUID')

class ApplicationRequestDTO(BaseDTO):
    uid: Optional[str] = None
    agency_uid: str  = Field(..., alias='agencyUID')
    is_endorsement: Optional[bool] = False
    is_cancellation: Optional[bool] = False
    broker_signature_email: Optional[str] = None
    type: Optional[str] = "Commercial"
    insured: InsuredDTO
    policies: list[PolicyDTO]
    custom_guid: Optional[str] = Field(default=None, alias='customGUID')

# RESPONSE SCHEMAS
# ===================================================================================================
    
class ApplicationResponseDTO(ApplicationRequestDTO):
    quotes: list[dict] = []

class ApplicationsResponseDTO(BaseDTO):
    agency_uid: str = Field(..., alias='agencyUID')
    applications: list[dict] = []
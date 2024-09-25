from typing import Optional, List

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


class IntermediaryDTO(BaseDTO):
    name: Optional[str] = None
    address: AddressDTO


class PolicyDTO(BaseDTO):
    carrier_uid: Optional[str] = Field(None, alias="carrierUid")
    intermediary_uid: Optional[str] = Field(None, alias="intermediaryUid")
    intermediary: Optional[IntermediaryDTO] = None
    policy_number: Optional[str] = None
    is_endorsement: Optional[bool] = False
    lob_uid: str = Field(..., alias="lobUid")
    policy_term: Optional[int] = None
    effective_date: str
    expiration_date: Optional[str] = None
    premium: float
    fees: PolicyFeeDTO
    minimum_earned_percent: Optional[int] = None
    days_to_cancel: Optional[int] = None
    has_short_rate_terms: Optional[bool] = False
    has_filings: Optional[bool] = False
    auditable_policy: Optional[bool] = False
    direct_appointment: Optional[bool] = False
    description: Optional[str] = None
    custom_guid: Optional[str] = Field(None, alias="customGuid")


class ApplicationRequestDTO(BaseDTO):
    uid: Optional[str] = None
    agency_uid: str = Field(..., alias="agencyUid")
    is_endorsement: Optional[bool] = False
    is_cancellation: Optional[bool] = False
    broker_signature_email: Optional[str] = None
    type: Optional[str] = "Commercial"
    insured: Optional[InsuredDTO] = None
    policies: list[PolicyDTO]
    custom_guid: Optional[str] = Field(default=None, alias="customGuid")


class PolicyEndorsementDTO(BaseDTO):
    lob_uid: str = Field(..., alias="lobUid")
    effective_date: str
    premium: Optional[float] = None
    description: Optional[str] = None
    fees: Optional[PolicyFeeDTO] = None


class EndorsementRequestDTO(BaseDTO):
    agency_uid: str = Field(..., alias="agencyUid")
    is_cancelation: Optional[bool] = False
    policies: list[PolicyEndorsementDTO]


# RESPONSE SCHEMAS
# ===================================================================================================


class ApplicationResponseDTO(ApplicationRequestDTO):
    quotes: list[dict] = []


class ApplicationsResponseDTO(BaseDTO):
    agency_uid: str = Field(..., alias="agencyUID")
    applications: list[dict] = []
    performance_stats: dict[str, int] = {}
    applications_status_stats: dict[str, int] = {}
    finance_companies_stats: dict[str, list] = {}

class AdminInsuredDTO(BaseDTO):
    name: str

class AdminPartnerDTO(BaseDTO): 
    uid: str 
    name: str

class AdminAgencyDTO(BaseDTO): 
    uid: str 
    name: str


class AdminCarrierDTO(BaseDTO): 
    uid: Optional[str]
    name: Optional[str]



class AdminApplicationResponseDTO(BaseDTO):
    uid: str  
    type: str  
    partner: AdminPartnerDTO
    agency: AdminAgencyDTO
    insured: AdminInsuredDTO
    carrier: Optional[AdminCarrierDTO]
    status: Optional[str]
    broker_signature_email: Optional[str]
    insured_signature_email: Optional[str]
    abandoned: bool
    is_deleted: Optional[bool]

class AdminApplicationsListResponseDTO(BaseDTO):
    count: int
    applications: List[AdminApplicationResponseDTO]
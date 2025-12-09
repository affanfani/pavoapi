from typing import Optional, List, Union
from datetime import datetime
from decimal import Decimal

from pydantic import Field
from .base import BaseDTO

from .address import AddressDTO, ContactDTO

# REQUEST SCHEMAS
# ===================================================================================================


class SendQuotesData(BaseDTO):
    email: str


class AcceptQuoteDTO(BaseDTO):
    application_status: str
    pfa_signed: bool = False
    dp_collected: bool = False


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

class CarriersDTO(BaseDTO):
    name: Optional[str] = None
    address: AddressDTO


class PolicyDTO(BaseDTO):
    carrier_uid: Optional[str] = Field(None, alias="carrierUid")
    carrier: Optional[CarriersDTO] = None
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
    type: Optional[str] = "Commercial"
    insured: Optional[InsuredDTO] = None
    agency_data: Optional[dict] = Field(default=None, alias="agencyData")
    created_by: Optional[int] = Field(default=None, alias="createdBy")
    confirmation_date: Optional[datetime] = None
    policies: list[PolicyDTO]
    custom_guid: Optional[str] = Field(default=None, alias="customGuid")
    firstlink_provider: Optional[bool] = None


class PolicyEndorsementDTO(BaseDTO):
    carrier_uid: Optional[str] = Field(None, alias="carrierUid")
    carrier: Optional[CarriersDTO] = None
    intermediary_uid: Optional[str] = Field(None, alias="intermediaryUid")
    intermediary: Optional[IntermediaryDTO] = None
    policy_number: Optional[str] = None
    is_endorsement: Optional[bool] = False
    lob_uid: str = Field(..., alias="lobUid")
    policy_term: Optional[int] = None
    effective_date: str
    expiration_date: Optional[str] = None
    premium: float
    fees: Optional[PolicyFeeDTO] = None
    minimum_earned_percent: Optional[int] = None
    days_to_cancel: Optional[int] = None
    has_short_rate_terms: Optional[bool] = False
    has_filings: Optional[bool] = False
    auditable_policy: Optional[bool] = False
    direct_appointment: Optional[bool] = False
    description: Optional[str] = None
    custom_guid: Optional[str] = Field(None, alias="customGuid")
    description: Optional[str] = None
    


class EndorsementRequestDTO(BaseDTO):
    agency_uid: str = Field(..., alias="agencyUid")
    is_cancelation: Optional[bool] = False
    policies: list[PolicyEndorsementDTO]


class ApplicationFileUpdateRequestDTO(BaseDTO):
    file_type: str

class UpdateStatusDTO(BaseDTO):
    applicationUid: str
    applicationStatus: str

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
    count: Optional[int] = None


# ADMIN SCHEMAS
# ===================================================================================================


class AdminInsuredDTO(BaseDTO):
    uid: str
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
    id: int
    uid: str
    type: str
    version: int
    partner: AdminPartnerDTO
    agency: AdminAgencyDTO
    insured: AdminInsuredDTO
    carrier: Optional[AdminCarrierDTO]
    status: Optional[str]
    status_created_at: Optional[datetime]
    status_updated_at: Optional[datetime]
    broker_email: Optional[str] = None
    insured_signature_email: Optional[str] = None
    abandoned: bool
    created_at: datetime
    updated_at: Optional[datetime]
    is_deleted: Optional[bool]
    selected_quotes: int
    finance_company: Optional[str] = None
    external_identifiers: Optional[str] = None
    quote_id:  Optional[str] = None


class AdminApplicationsListResponseDTO(BaseDTO):
    count: int
    applications: List[AdminApplicationResponseDTO]


# application Id Response
class AdminProviderIdDTO(BaseDTO):
    uid: str
    name: str


class AdminQuoteIdDTO(BaseDTO):
    quote_uid: str
    quote_id: str
    provider: AdminProviderIdDTO
    external_identifiers: str
    apr: Optional[Union[Decimal, float, str]]
    interest_rate: Optional[Union[Decimal, float, str]]
    finance_charge: Optional[Union[Decimal, float, str]]
    fee: Optional[Union[Decimal, float, str]]
    due_at_signing: Optional[Union[Decimal, float, str]]
    amount_financed: Optional[Union[Decimal, float, str]]
    payment_amount: Optional[Union[Decimal, float, str]]
    number_of_payments: Optional[int]
    first_payment_due: Optional[datetime]
    quote_url: Optional[str]
    status: Optional[str]


class AdminAddressIdDTO(BaseDTO):
    address1: Optional[str]
    address2: Optional[str]
    zip: Optional[str]
    city: Optional[str]
    state: Optional[str]
    country: Optional[str]


class AdminCarrierIdDTO(BaseDTO):
    uid: str
    name: str


class AdminIntermediaryIdDTO(BaseDTO):
    uid: str
    name: str


class AdminLineOfBusinessIdDTO(BaseDTO):
    uid: str
    name: str


class AdminInsuredIdDTO(BaseDTO):
    insured_uid: str
    name: str
    dba: Optional[str]
    business_address_uid: str
    contact_uid: str
    contact_name: Optional[str]
    contact_email: Optional[str]
    contact_phone: Optional[str]
    contact_fax: Optional[str]
    business_address: AdminAddressIdDTO


class AdminFeeDTO(BaseDTO):
    fee_type_name: str
    fee_amount: float


class AdminPolicyIdDTO(BaseDTO):
    policy_uid: str
    policy_number: Optional[str]
    line_of_business: AdminLineOfBusinessIdDTO
    intermediary: AdminIntermediaryIdDTO
    effective_date: datetime
    expiration_date: datetime
    carrier: AdminCarrierIdDTO
    fees: list[AdminFeeDTO]
    premium: Decimal
    minimum_earned_percent: Decimal
    policy_term: int
    policy_term_unit: str
    has_short_rate_terms: bool
    days_to_cancel: int
    has_filings: bool
    auditable_policy: bool
    created_at: datetime
    updated_at: Optional[datetime]





class AdminFileIdDTO(BaseDTO):
    id: Optional[int] = None
    name: str
    file_type: str
    created_at: datetime
    url: Optional[str]

class AdminEndorsementIdDTO(BaseDTO):
    endorsement_uid: str
    policy_uid: Optional[str]  
    effective_date: Optional[datetime]
    premium: Optional[float]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    fees: List[AdminFeeDTO]


    expiration_date: Optional[datetime]
    minimum_earned_percent: Optional[float]
    days_to_cancel: Optional[int]
    auditable_policy: Optional[bool]
    has_filings: Optional[bool]
    has_short_rate_terms: Optional[bool]


    carrier_name: Optional[str]
    line_of_business_name: Optional[str]
    intermediary_name: Optional[str]
    down_payment: Optional[float] = None

class AdminPaymentIdDTO(BaseDTO):
    payment_data: Optional[dict]
    endorsements: Optional[List[AdminEndorsementIdDTO]] = None
    
class AdminApplicationDTO(BaseDTO):
    id: int
    application_uid: str
    version_id: int
    custom_guid: Optional[str]
    application_type: str
    agency_uid: str
    agency_name: str
    insured_uid: str
    abandoned: bool
    broker_signature_email: Optional[str] = None
    insured_signature_email: Optional[str] = None
    broker_email: Optional[str]
    created_at: datetime
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    application_status: str
    status_created_at: datetime
    status_updated_at: Optional[datetime]
    insured: AdminInsuredIdDTO
    policies: List[AdminPolicyIdDTO]
    endorsements: List[AdminEndorsementIdDTO]
    quotes: List[AdminQuoteIdDTO]
    file: Optional[list[AdminFileIdDTO]]
    payments: Optional[AdminPaymentIdDTO] = None


# ========================================================
# update application:
class AdminUpdateApplication(BaseDTO):
    AccountNumber: str


class AdminExternalIdentifier(BaseDTO):
    import_id: Optional[str]
    QuoteNumber: str


class AdminAcceptIdentifier(BaseDTO):
    AdminExternalIdentifier
    AdminUpdateApplication


class AdminQuoteStatusDTO(BaseDTO):
    ListStatus: list[str] = []


class AdminUpdateQuoteStatusDTO(BaseDTO):
    status: str


class AdminUpdateApplicationStatus(BaseDTO):
    application_uid: Optional[str]
    status: str

class ApplicationNoteCreateDTO(BaseDTO):
    application_uid: str
    text: str
    is_admin: Optional [bool] = None
    agency_uid:  Optional[str] = None
    broker_name: Optional[str] = None
    deleted_at:  Optional[str] = None
    deleted_by:  Optional[str] = None

class DeleteNoteRequest(BaseDTO):
    name: str  

class ApplicationDTORefreshQuote(BaseDTO):
    quote_id: Optional[str] = None

class ApplicationDisbursementDTO(BaseDTO):
    application_uid: str
    amount: float
    fees: float
    payment_sent_on: datetime
    pay_to: str
    policyUid: str
    endorsementUid: Optional[str]= None
    notes: Optional[str] = None

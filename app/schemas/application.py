from typing import Optional

from pydantic import Field
from .base import BaseDTO

from .address import AddressDTO, ContactDTO

# REQUEST SCHEMAS
# ===================================================================================================

class InsuredDTO(BaseDTO):
    name: str
    address: AddressDTO
    contact: ContactDTO

class CarrierDTO(BaseDTO):
    uid: str

class IntermediaryDTO(BaseDTO):
    uid: str
    placement: Optional[int] = 1

class PolicyFeeDTO(BaseDTO):
    type: str
    amount: float

class PolicyDTO(BaseDTO):
    carrier: CarrierDTO
    intermediaries: list[IntermediaryDTO]
    policy_number: str
    lob: str
    policy_term: int
    effective_date: str
    expiration_date: str
    premium: float
    fees: list[PolicyFeeDTO]
    minimum_earned_percent: int
    days_to_cancel: str
    has_short_rate_terms: bool
    has_filings: bool
    custom_guid: str = Field(..., alias='customGUID')

class ApplicationRequestDTO(BaseDTO):
    uid: Optional[str] = None
    agency_uid: str  = Field(..., alias='agencyUID')
    is_endorsement: Optional[bool] = None
    is_cancellation: Optional[bool] = None
    broker_signature_email: Optional[str] = None
    type: Optional[str] = "Commercial"
    insured: InsuredDTO
    policies: list[PolicyDTO]
    custom_guid: Optional[str] = Field(default=None, alias='customGUID')

# RESPONSE SCHEMAS
# ===================================================================================================
    
class ApplicationResponseDTO(ApplicationRequestDTO):
    application_uid: str = Field(..., alias='applicationUID')
    quotes: list[dict] = []


# Function to convert a request DTO to a response DTO
def convert_request_to_response(request_dto: ApplicationRequestDTO, application_uid: str, quotes: list) -> ApplicationResponseDTO:
    # Convert the request DTO to a dictionary and add the AgencyUID
    response_data = request_dto.model_dump()
    response_data["application_uid"] = application_uid
    response_data["quotes"] = quotes
    
    # Create an AgencyResponseDTO instance from the dictionary
    response_dto = ApplicationResponseDTO.model_validate(response_data)
    return response_dto
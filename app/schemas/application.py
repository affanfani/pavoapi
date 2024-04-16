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
    quotes: list[dict] = []

class ApplicationsResponseDTO(BaseDTO):
    agency_uid: str = Field(..., alias='agencyUID')
    applications: list[dict] = []




# Functions to convert a request DTO to a response DTO
# ===================================================================================================
    
def create_application_response(request_dto: ApplicationRequestDTO, application_uid: str, quotes: list) -> ApplicationResponseDTO:
    
    response_data = request_dto.model_dump()
    response_data["uid"] = application_uid
    response_data["quotes"] = quotes
    
    response_dto = ApplicationResponseDTO.model_validate(response_data)
    return response_dto

def create_endorsement_response(request_dto: ApplicationRequestDTO, policies: list) -> ApplicationRequestDTO:
    
    response_data = request_dto.model_dump()
    response_data["policies"] = policies
    
    response_dto = ApplicationRequestDTO.model_validate(response_data)
    return response_dto

def list_applications_response(agency_uid: str, applications: list) -> ApplicationsResponseDTO:
   
    response_data = {}
    response_data["agency_uid"] = agency_uid

    status = "created"
    for application in applications:
        if application["status"]["cancelled"] == True:
            status = "cancelled"
        elif application["status"]["intentToCancel"] == True:
            status = "intentToCancel"
        elif application["status"]["activated"] == True:
            status = "activated"
        elif application["status"]["brokerSigned"] == True:
            status = "brokerSigned"
        elif application["status"]["insuredSigned"] == True:
            status = "insuredSigned"
        elif application["status"]["quoteSelected"] == True:
            status = "quoteSelected"
        
        application.pop("status")
        application["status"] = status

    response_data["applications"] = applications

    response_dto = ApplicationsResponseDTO.model_validate(response_data)
    return response_dto
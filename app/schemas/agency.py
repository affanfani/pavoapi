from typing import Optional, List

from pydantic import Field, BaseModel
from .base import BaseDTO
from datetime import datetime
from app.schemas.user import UserAgencyResponseDTO

from .address import AddressDTO, ContactDTO

class AgencyDataDTO(BaseDTO):
    name: str
    license: str
    licenseState: str
    address: AddressDTO
    agent: ContactDTO
    yearsInBusiness: int
    employees: int
    annualVolume: str
    annualPremium: str
    brokerAddOnPoints: str
    financeBrokerFees: bool
    eoFileName: Optional[str] = None
    signatureFileName: str

class InviteDTO(BaseDTO):
    name: str
    email: str

class UserDTO(BaseDTO):
    email: str
    name: Optional[str] = None
    is_admin: Optional[bool] = Field(None, alias='isAdmin')
    is_approved: Optional[bool] = Field(None, alias='isApproved')
    
class UpdateAgencyDetailsDTO(BaseModel):
    name: str
    license_number: Optional[str]
    license_state: Optional[str]
    approved: Optional[int]
    address: Optional[str]
    city: Optional[str]
    state: Optional[str]
    zip: Optional[str]
    phone: Optional[str]
    years_in_business: Optional[int]
    employees: Optional[int]
    annual_volume: Optional[str]
    annual_premiums: Optional[str]
    referral_code: Optional[str] 
    
# REQUEST SCHEMAS
# ===================================================================================================

class AgencyRequestDTO(BaseDTO):
    agencyData: AgencyDataDTO
    
class InviteRequestDTO(BaseDTO):
    agencyUid: str
    invites: list[InviteDTO]

class UserUpdateRequestDTO(BaseDTO):
    agency_uid: str = Field(..., alias='agencyUid')
    user: UserDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class AgencyResponseDTO(AgencyDataDTO):
    agencyUid: str

# Function to convert a request DTO to a response DTO
def convert_request_to_response(request_dto: AgencyRequestDTO, agency_uid: str) -> AgencyResponseDTO:
    # Convert the request DTO to a dictionary and add the AgencyUID
    response_data = request_dto.model_dump()
    response_data["agencyUid"] = agency_uid
    
    # Create an AgencyResponseDTO instance from the dictionary
    response_dto = AgencyResponseDTO.model_validate(response_data)
    return response_dto


# Admin Agency RESPONSE SCHEMAS
# ===================================================================================================

class AdminAgencyDTO(BaseDTO):
    name: str
    city: str
    address: str
    state: str
    approved: bool
    hasEOFile: bool
    signupDate: datetime

class AdminAgenciesResponseDTO(BaseDTO):
    agencies: list[AdminAgencyDTO]


# Admin update Agency RESPONSE SCHEMAS
# ===================================================================================================
class ApprovalUpdate(BaseDTO):
    approved: bool

class AgencyDetailResponseDTO:
    id: int
    agency_uid: Optional[str]
    name: str
    license_number: str
    license_state: str
    address: str
    city: str
    state: str
    zip: str
    phone: str
    years_in_business: int
    employees: int
    annual_volume: str
    annual_premiums: str
    eo_file: Optional[str]
    referral_code: Optional[str]
    approved: int
    created_at: datetime
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    users: List[UserAgencyResponseDTO]
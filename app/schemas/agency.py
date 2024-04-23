from typing import Optional

from pydantic import Field
from .base import BaseDTO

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
    opt: str

class FilesDTO(BaseDTO):
    eoFile: str
    signature: str

class InviteDTO(BaseDTO):
    name: str
    email: str

class UserDTO(BaseDTO):
    email: str
    name: Optional[str] = None
    is_admin: Optional[bool] = Field(None, alias='isAdmin')
    is_approved: Optional[bool] = Field(None, alias='isApproved')
    
# REQUEST SCHEMAS
# ===================================================================================================

class AgencyRequestDTO(BaseDTO):
    agencyData: AgencyDataDTO
    files: Optional[FilesDTO]

class InviteRequestDTO(BaseDTO):
    agencyUID: str
    invites: list[InviteDTO]

class UserUpdateRequestDTO(BaseDTO):
    agency_uid: str = Field(..., alias='agencyUID')
    user: UserDTO

# RESPONSE SCHEMAS
# ===================================================================================================
    
class AgencyResponseDTO(AgencyDataDTO):
    agencyUID: str
    signatureURL: str


# Function to convert a request DTO to a response DTO
def convert_request_to_response(request_dto: AgencyRequestDTO, agency_uid: str, signature_url) -> AgencyResponseDTO:
    # Convert the request DTO to a dictionary and add the AgencyUID
    response_data = request_dto.model_dump()
    response_data["agencyUID"] = agency_uid
    response_data["signatureURL"] = signature_url
    
    # Create an AgencyResponseDTO instance from the dictionary
    response_dto = AgencyResponseDTO.model_validate(response_data)
    return response_dto
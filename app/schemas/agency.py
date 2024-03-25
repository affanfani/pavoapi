from typing import Optional
from .base import BaseDTO

from .address import AddressDTO, ContactDTO

# REQUEST SCHEMAS
# ===================================================================================================

class AgencyRequestDTO(BaseDTO):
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
    eoFile: str
    signature: str

# RESPONSE SCHEMAS
# ===================================================================================================
    
class AgencyResponseDTO(AgencyRequestDTO):
    agencyUID: str


# Function to convert a request DTO to a response DTO
def convert_request_to_response(request_dto: AgencyRequestDTO, agency_uid: str) -> AgencyResponseDTO:
    # Convert the request DTO to a dictionary and add the AgencyUID
    response_data = request_dto.model_dump()
    response_data["agencyUID"] = agency_uid
    
    # Create an AgencyResponseDTO instance from the dictionary
    response_dto = AgencyResponseDTO.model_validate(response_data)
    return response_dto
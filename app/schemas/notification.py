from pydantic import BaseModel, Field

from .address import AddressDTO, ContactDTO

class SlackNotificationDTO(BaseModel):
    entry_type: str = Field(..., regex="^(carrier|wholesaler)$")
    name: str

class EmailNotificationDTO(BaseModel):
    to: str
    subject: str
    body: str

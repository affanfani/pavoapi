from typing import Optional
from .base import BaseDTO

# REQUEST SCHEMAS
# ===================================================================================================


class SignatureRequestDTO(BaseDTO):
    email: Optional[str] = None
    application_uid: Optional[str] = None
    quote_uid: Optional[str] = None
    signature_file_name: Optional[str]
    signerFullName: Optional[str] = None
    signerJobTitle: Optional[str] = None

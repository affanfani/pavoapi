from typing import Optional, List, Union
from datetime import datetime
from decimal import Decimal

from pydantic import Field
from .base import BaseDTO

# ========================================================
# REQUEST SCHEMAS ADMIN
# ========================================================
class AdminReplaceFileRequestDTO(BaseDTO):
    filename: str
    content_type: str
    application_uid: str
    file_category: Optional[str] = None  # "PFA", "SignedPFA", "Other"
    file_id: Optional[str] = None        # ID del archivo en DB si aplica
    
    
class AdminUpdateApplicationFileRequestDTO(BaseDTO):
    name: Optional[str]
    type: Optional[str]
    url: Optional[str]


# ========================================================
# RESPONSE SCHEMAS ADMIN
# ========================================================

class AdminUpdateApplicationFileResponse(BaseDTO):
    application_uid: Optional[str]
    name: Optional[str]
    type: Optional[str]
    url: Optional[str]



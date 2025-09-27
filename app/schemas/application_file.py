from typing import Optional, List, Union
from datetime import datetime
from decimal import Decimal

from pydantic import Field
from .base import BaseDTO

# ========================================================
# REQUEST SCHEMAS ADMIN
# ========================================================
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



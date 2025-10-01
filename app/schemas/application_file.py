from typing import Optional
from fastapi import Form
from .base import BaseDTO

# ========================================================
# REQUEST SCHEMAS ADMIN
# ========================================================
class AdminReplaceFileRequestDTO(BaseDTO):
    file_id: Optional[int] = None 
    application_uid: str
    filename: str
    content_type: str    
    file_category: str  # "PFA", "SignedPFA", "Other"
    
    
    @classmethod
    def as_form(
        cls,
        file_id: Optional[int] = Form(None),
        application_uid: str = Form(...),
        filename: str = Form(...),
        content_type: str = Form(...),        
        file_category: str = Form(...),
        
    ):
        return cls(
            file_id=file_id,
            application_uid=application_uid,
            filename=filename,
            content_type=content_type,            
            file_category=file_category
        )
    
    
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



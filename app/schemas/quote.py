from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal
from fastapi import UploadFile


class UpdateQuoteDTO(BaseModel):    
    quote_id: Optional[str] = None
    quote_number: Optional[str] = None
    apr: Optional[Decimal] = None
    amount_financed: Optional[Decimal] = None
    finance_charge: Optional[Decimal] = None    
    due_at_signing: Optional[Decimal] = None
    first_payment_due: Optional[datetime] = None
    number_of_payments: Optional[int] = None
    payment_amount: Optional[Decimal] = None
    external_identifiers: Optional[str] = None
    upload_file: Optional[UploadFile] = None 


class UpdateQuoteBase64DTO(BaseModel):    
    quote_id: Optional[str] = None
    quote_number: Optional[str] = None
    apr: Optional[Decimal] = None
    amount_financed: Optional[Decimal] = None
    finance_charge: Optional[Decimal] = None    
    due_at_signing: Optional[Decimal] = None
    first_payment_due: Optional[datetime] = None
    number_of_payments: Optional[int] = None
    payment_amount: Optional[Decimal] = None
    external_identifiers: Optional[str] = None
    upload_file_base64: Optional[str] = None
    file_name: Optional[str] = None
    file_type: Optional[str] = None
    account_number: Optional[str] = None

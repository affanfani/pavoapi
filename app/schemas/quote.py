from typing import Optional
from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal


class UpdateQuoteDTO(BaseModel):
    quote_id: Optional[str] = None
    apr: Optional[Decimal] = None
    amount_financed: Optional[Decimal] = None
    finance_charge: Optional[Decimal] = None    
    due_at_signing: Optional[Decimal] = None
    first_payment_due: Optional[datetime] = None
    external_identifiers: Optional[str] = None
    number_of_payments: Optional[int] = None
    payment_amount: Optional[Decimal] = None
    quote_url: Optional[str] = None 
    
from typing import Optional, List, Union
from datetime import datetime
from decimal import Decimal

from pydantic import Field
from .base import BaseDTO

# REQUEST SCHEMAS
# ===================================================================================================

class ClaimRequestDTO(BaseDTO):
    user_id: int
    carrier_name: str
    carrier_website: str
    carrier_address: str
    carrier_city: str
    carrier_state: str
    carrier_zip: str
    carrier_rep_name: str
    carrier_rep_email: str
    carrier_approval: str
    insured_name: str
    insured_pol_number: str
    insured_address: str
    insured_city: str
    insured_state: str
    insured_zip: str
    insured_pol_effective_date: datetime
    insured_pol_expiration_date: datetime
    insured_email: str
    insured_phone: str
    coverage_type: str
    coverage_type_payment: str
    coverage_type_sublimit: str
    payment_name: str
    payment_address: str
    payment_city: str
    payment_state: str
    payment_zip: str
    payment_email: str
    payment_phone: str
    payment_relationship: str
    payment_number: int
    payment_add_paymnets: bool
    payment_release: bool
    payment_docs_completed: bool
    claim_number: str
    claim_tpa: str
    claim_adjuster: str
    claim_adjuster_email: str
    claim_date_time: datetime
    claim_address: str
    claim_city: str
    claim_state: str
    claim_zip: str
    claim_description: str
    payment_method: str
    payment_id: str
    payment_date: datetime
    payment_amount: Decimal
    payment_from_name: str
    payment_memo: str
    signature_file: str
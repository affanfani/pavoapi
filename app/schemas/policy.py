from typing import Optional
from .base import BaseDTO
from datetime import datetime
from enum import Enum
import decimal


class PolicyTermUnit(str, Enum):
    days = 'days'
    months = 'months'
    years = 'years'

class PolicyDTO(BaseDTO):
    policy_uid: str
    application_id: Optional[int] = None
    is_endorsement: Optional[bool] = None
    is_cancellation: Optional[bool] = None
    carrier_uid: Optional[str] = None
    policy_number: Optional[str] = None
    intermediary_uid: Optional[str] = None
    line_of_business_uid: Optional[str] = None
    effective_date: Optional[str] = None
    expiration_date: Optional[str] = None
    policy_term: Optional[int] = None
    policy_term_unit: Optional[PolicyTermUnit] = None
    premium: Optional[float] = None
    minimum_earned_percent: Optional[float] = None
    days_to_cancel: Optional[int] = None
    has_short_rate_terms: Optional[bool] = None
    has_filings: Optional[bool] = None
    auditable_policy: Optional[bool] = None
    description: Optional[str] = None
    custom_guid: Optional[str] = None
    direct_appointment: Optional[bool] = None
    tax_stamp_fee: Optional[float] = None
    policy_fee: Optional[float] = None
    broker_fee: Optional[float] = None

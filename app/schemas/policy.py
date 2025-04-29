from typing import Optional
from .base import BaseDTO
from datetime import datetime
from enum import Enum

class PolicyTermUnit(str, Enum):
    days = 'days'
    months = 'months'
    years = 'years'

class PolicyDTO(BaseDTO):
    policy_uid: str
    application_id: Optional[int]
    is_endorsement: Optional[bool]
    is_cancellation: Optional[bool]
    carrier_uid: Optional[str]
    policy_number: Optional[str]
    line_of_business_uid: Optional[str]
    effective_date: Optional[datetime]
    expiration_date: Optional[datetime]
    policy_term: Optional[int]
    policy_term_unit: Optional[PolicyTermUnit]
    premium: Optional[float]
    minimum_earned_percent: Optional[float]
    days_to_cancel: Optional[int]
    has_short_rate_terms: Optional[bool]
    has_filings: Optional[bool]
    auditable_policy: Optional[bool]
    description: Optional[str]
    custom_guid: Optional[str]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    deleted_at: Optional[datetime]
    direct_appointment: Optional[bool]

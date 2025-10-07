from datetime import datetime
from typing import Optional, Any
from pydantic import field_validator, model_validator
from pydantic_extra_types.payment import PaymentCardNumber
from .base import BaseDTO
from pydantic import Field

class CreditCardDTO(BaseDTO):
    account_holder: str
    card_number: PaymentCardNumber
    cvc: str
    expiration_month: str
    expiration_year: str
    zip_code: str

    @field_validator('cvc')
    def validate_cvc(cls, value):
        # Ensure the CVC is exactly 3 digits long
        if len(value) != 3 or not value.isdigit():
            raise ValueError('CVC must be exactly 3 digits long.')
        return value
    
    
    @field_validator('expiration_month')
    def validate_expiration_month(cls, value):
        # Ensure the expiration_month is exactly 2 digits long and in the range of 01-12
        if not (1 <= int(value) <= 12) or len(value) != 2 or not value.isdigit():
            raise ValueError('Expiration month must be a valid month between 01 and 12.')
        return value

    @field_validator('expiration_year')
    def validate_expiration_year(cls, value):
        # Ensure the expiration_year is exactly 4 digits long and is in the future
        current_year = datetime.now().year
        if not (current_year <= int(value) <= current_year + 10) or len(value) != 4 or not value.isdigit():
            raise ValueError('Expiration year must be a valid year between the current year and the next 10 years.')
        return value
 

class BankAccountDTO(BaseDTO):
    account_holder: str
    account_number: str
    routing_number: str
    account_type: str
    
# REQUEST SCHEMAS
# ===================================================================================================

class PaymentRequestDTO(BaseDTO):
    application_uid: str
    quote_uid: Optional[str] = None
    payment_type: str
    payment_method: str
    credit_card: Optional[CreditCardDTO] = None
    bank_account: Optional[BankAccountDTO] = None
    notes: Optional[str] = None
    paid_amount: Optional[float] = None
    autopay: bool = False
    first_cc: Optional[bool] = None
    first_cc_recurring: Optional[bool] = None
    transaction_id : Optional[str] = None
    paid_by : Optional[str] = None

    @model_validator(mode='before')
    def check_payment_method(cls, values):
        payment_method = values.get('payment_method')
        credit_card = values.get('credit_card')
        bank_account = values.get('bank_account')
        first_cc = values.get('first_cc')
        first_cc_recurring = values.get('first_ccrecurring')
        transaction_id = values.get('transaction_id')

        if (payment_method == 'credit_card' and credit_card is None) and not (first_cc or first_cc_recurring):
            raise ValueError('Credit card details must be provided for credit card payments.')
        if payment_method == 'bank_account' and bank_account is None:
            raise ValueError('Bank account details must be provided for bank account payments.')
        if first_cc and transaction_id is None:
            raise ValueError('Transaction_id must be providid for first onetime cc payments')

        return values
    
class payeeDTO(BaseDTO):
    payment_type: str
    category: str
    transaction: str
    transaction_type: str
    company_name: str
    contact_name: str
    contact_email: str
    phone_number: str
    
class policyHolderAddressDTO(BaseDTO):
    address1: str
    city: str
    state: str
    zip_code: str

class policyHolderDTO(BaseDTO):
    name_insured: str
    policy_number: str
    carrier_name: str
    coverage_type: str
    address: policyHolderAddressDTO
    email: str
    effective_date: str
    description: Optional[str] = None

class paymentDetailsDTO(BaseDTO):
    accounting_number: str
    memo: str
    payment_amount: float
    due_date: str
    statement: str

class makePaymentRequestDTO(BaseDTO):
    payee_data: payeeDTO
    policy_holder_data: policyHolderDTO
    payment_details: paymentDetailsDTO
    agency_uid: str

class postPaymentRequestDTO(BaseDTO):
    payment_uid: str
    payment_method: str
    credit_card: Optional[CreditCardDTO] = None
    bank_account: Optional[BankAccountDTO] = None
    notes: Optional[str] = None
    
# RESPONSE SCHEMAS
# ===================================================================================================

class createPaymentResponseDTO(BaseDTO):
    payment_uid: str

class PayeeResponseDTO(BaseDTO):
    payment_type: str
    category: str
    transaction: str
    transaction_type: str
    company_name: str
    contact_name: str
    contact_email: str
    phone_number: str

class PolicyHolderResponseDTO(BaseDTO):
    insured_name: str
    policy_number: str
    carrier_name: str
    coverage_type: str
    address: str
    city: str
    state: str
    zip: str
    email: str
    effective_date: str

class AccountDetailsResponseDTO(BaseDTO):
    accounting_number: str
    memo: str
    payment_amount: float
    due_date: str
    statement_path: str
class PaymentResponseDTO(BaseDTO):
    payment_uid: str
    agency_uid: str
    status: str
    payee: PayeeResponseDTO
    policy_holder: PolicyHolderResponseDTO
    description: Optional[str] = None
    account_details: AccountDetailsResponseDTO

# admin paymentDTO
class AdminPaymentDTO(BaseDTO):
    payment_amount: float = Field(..., alias="amount")
    payment_fee_amount: float = Field(0.0, alias="fee_amount")
    payment_type: str = Field(..., alias="type")
    payment_date: datetime = Field(..., alias="date")
    payment_status: Optional[str] = Field(None, alias="paymentStatus")
    payment_method: str = Field(..., alias="method")
    endorsement_uid: Optional[str] =  Field(... , alias= "endorsementUid")

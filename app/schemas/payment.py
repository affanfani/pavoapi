from typing import Optional
from pydantic import field_validator, model_validator
from .base import BaseDTO

class CreditCardDTO(BaseDTO):
    account_holder: str
    card_number: str
    cvc: str
    expiration_month: str
    expiration_year: str
    zip_code: str

    @field_validator('card_number')
    def validate_card_number(cls, value):
        # Ensure the card number is exactly 16 digits long
        if len(value) != 16 or not value.isdigit():
            raise ValueError('Card number must be exactly 16 digits long.')
        # Ensure the card number starts with a specific digit (e.g., 4 for Visa)
        if value[0] not in {'4', '5', '6'}:  # Example: 4 for Visa, 5 for MasterCard, 6 for Discover
            raise ValueError('Card number must start with 4, 5, or 6.')
        return value

    @field_validator('cvc')
    def validate_cvc(cls, value):
        # Ensure the CVC is exactly 3 digits long
        if len(value) != 3 or not value.isdigit():
            raise ValueError('CVC must be exactly 3 digits long.')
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
    payment_type: str
    payment_method: str
    credit_card: Optional[CreditCardDTO] = None
    bank_account: Optional[BankAccountDTO] = None
    notes: Optional[str] = None

    @model_validator(mode='before')
    def check_payment_method(cls, values):
        payment_method = values.get('payment_method')
        credit_card = values.get('credit_card')
        bank_account = values.get('bank_account')

        if payment_method == 'credit_card' and credit_card is None:
            raise ValueError('Credit card details must be provided for credit card payments.')
        if payment_method == 'bank_account' and bank_account is None:
            raise ValueError('Bank account details must be provided for bank account payments.')

        return values

# RESPONSE SCHEMAS
# ===================================================================================================

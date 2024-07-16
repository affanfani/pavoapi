import base64
import requests
import os
from datetime import datetime

from app.schemas.payment import PaymentRequestDTO
from app.utils.exceptions import PassthroughException
from app.utils.slack import Slack
from app.utils.epay_api import EPayAPI

from app.db.database import SessionLocalPortal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class PaymentService:
    
    def __init__(self):
        self = self
        self.headers = None
        self.payment = None
        self.api = EPayAPI()

    async def down_payment(self, payment: PaymentRequestDTO):
        
        self.payment = payment

        db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        db_session = Session()

        application_uid = payment.application_uid
        
        sql_text = text("SELECT isd.insured_name as insured_name, isd.contact->>'email' as email FROM reference.insured as isd INNER JOIN funnel.application as app ON isd.insured_uid = app.insured_uid WHERE app.application_uid = :application_uid LIMIT 1")
        application = db_session.execute(sql_text, {"application_uid": application_uid}).fetchone()

        token = self.create_token(application)
        token_id = token.headers["Location"].split("/")[-1]

        if self.validate_token(token_id):
            body_data = {
                "payer": application.insured_name,
                "amount": payment.amount,
                "emailAddress": application.email,
                "tokenId": token_id,
                "sendReceipt": True
            }

            if payment.notes:
                body_data["comments"] = payment.notes

            response = self.api.make_request("POST", "/transactions", body_data)
            transaction_id = response.headers["Location"].split("/")[-1]

            try:
                sql_text = text("""
                    INSERT INTO mapping.application_payments (application_uid, transaction_id, amount, fees) 
                    VALUES (:application_uid, :transaction_id, :payment_amount, :fees)
                """)
                params = {
                    "application_uid": application_uid,
                    "transaction_id": transaction_id,
                    "payment_amount": payment.amount,
                    "fees": None
                }
                
                db_session.execute(sql_text, params)
                db_session.commit()
            except Exception as e:
                db_session.rollback()
                print(f"An error occurred: {e}")
            finally:
                db_session.close()

            return True

        else:
            return PassthroughException("Token validation failed")

    def create_token(self, application):
        body_data = {
            "payer": application.insured_name,
            "emailAddress": application.email,
            "attributeValues": {
                "quoteNumber": 4321
            }
        }

        if self.payment.payment_method == "ACH":
            body_data["bankAccountInformation"] = {
                "accountHolder": self.payment.bank_account.account_holder,
                "accountNumber": self.payment.bank_account.account_number,
                "routingNumber": self.payment.bank_account.routing_number,
                "accountType": self.payment.bank_account.account_type
            }
        elif self.payment.payment_method == "CC":
            body_data["creditCardInformation"] = {
                "accountHolder": self.payment.credit_card.account_holder,
                "cardNumber": self.payment.credit_card.card_number,
                "cvc": self.payment.credit_card.cvc,
                "month": self.payment.credit_card.expiration_month,
                "year": self.payment.credit_card.expiration_year,
                "postalCode": self.payment.credit_card.zip_code
            }

        response = self.api.make_request("POST", "/tokens", body_data)
        return response
    
    def validate_token(self, token_id):
        response = self.api.make_request("GET", f"/tokens/{token_id}")
        return True if response.status_code == 200 else False

    async def get_transaction_fees(self, amount):
        response = self.api.make_request("GET", f"/transactionFees?amount={amount}")
        return response.json()
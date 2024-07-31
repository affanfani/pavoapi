import base64
import requests
import os
from datetime import datetime

from app.schemas.payment import PaymentRequestDTO
from app.utils.exceptions import PassthroughException, BadRequestException
from app.utils.pavo_api import PavoAPI
from app.utils.slack import Slack
from app.utils.epay_api import EPayAPI

from app.db.database import SessionLocal

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class PaymentService:
    
    def __init__(self):
        self = self
        self.headers = None
        self.payment = None
        self.api = EPayAPI()
        self.pavoApi = PavoAPI()
        self.impersonationKey = None

    async def get_payment_information(self, application_uid):
            
            db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
            engine = create_engine(db_url)
            Session = sessionmaker(bind=engine)
            db_session = Session()

            sql_text = text("""
                SELECT app.application_uid, isd.insured_name, qte.external_identifiers, pro.short_name, qte.quote_terms, apy.transaction_id
                FROM funnel.application as app
                INNER JOIN reference.insured as isd ON app.insured_uid = isd.insured_uid
                INNER JOIN funnel.quote as qte ON qte.application_uid = app.application_uid
                INNER JOIN reference.provider as pro ON qte.provider_uid = pro.provider_uid
                LEFT OUTER JOIN mapping.application_payments as apy ON app.application_uid = apy.application_uid
                WHERE app.application_uid = :application_uid
                AND qte.accepted = TRUE
            """)
            
            application = db_session.execute(sql_text, {"application_uid": application_uid}).fetchone()


            
            if application:
                financing_details = {
                    "down_payment": application.quote_terms["due_at_signing"],
                    "amount_financed": application.quote_terms["amount_financed"],
                    "number_of_payments": application.quote_terms["number_of_payments"],
                    "monthly_payment": application.quote_terms["payment_amount"]
                }

                fees = await self.get_transaction_fees(application.quote_terms["due_at_signing"])

                total = {
                    "cc": application.quote_terms["due_at_signing"] + fees["creditCardPayerFee"],
                    "ach": application.quote_terms["due_at_signing"] + fees["achPayerFee"]
                }

                payment_details = {
                    "amount": application.quote_terms["due_at_signing"],
                    "fees": fees,
                    "total": total
                }
                
                return {
                    "application_uid": application.application_uid,
                    "insured": application.insured_name,
                    "provider": application.short_name,
                    "down_payment_completed": True if application.transaction_id else False,
                    "set_payments": False,
                    "set_payments_completed": False,
                    "financing_details": financing_details,
                    "payment_details": payment_details,
                }
            else:
                return None
    
    async def make_payment(self, payment: PaymentRequestDTO):
        
        self.payment = payment

        db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        db_session = Session()

        application_uid = payment.application_uid
        
        sql_text = text(
            """
            SELECT isd.insured_name as insured_name, isd.contact->>'email' as email, quo.quote_terms, quo.external_identifiers, quo.quote_parameters
            FROM reference.insured as isd 
            INNER JOIN funnel.application as app ON isd.insured_uid = app.insured_uid 
            INNER JOIN funnel.quote as quo ON quo.application_uid = app.application_uid
            WHERE app.application_uid = :application_uid
            AND quo.accepted = TRUE
            LIMIT 1
            """)
        application = db_session.execute(sql_text, {"application_uid": application_uid}).fetchone()
        
        token_response = self.create_token(application)
        if token_response.status_code != 201:
            raise PassthroughException(status_code=token_response.status_code, detail=token_response.json()["message"])

        token_id = token_response.headers["Location"].split("/")[-1]

        validation_response = self.validate_token(token_id)
        if validation_response.status_code == 200:
            body_data = {
                "payer": application.insured_name,
                "amount": application.quote_terms["due_at_signing"],
                "emailAddress": application.email,
                "tokenId": token_id,
                "sendReceipt": True
            }

            if payment.notes:
                body_data["comments"] = payment.notes

            headers = self.get_headers()
            
            response = self.api.make_request("POST", "/transactions", body_data, headers=headers)
            
            if response.status_code != 201:
                raise PassthroughException(status_code=response.status_code, detail=response.json()["message"])
            
            transaction_id = response.headers["Location"].split("/")[-1]

            try:
                sql_text = text("""
                    INSERT INTO mapping.application_payments (application_uid, transaction_id, amount, fees) 
                    VALUES (:application_uid, :transaction_id, :payment_amount, :fees)
                """)
                params = {
                    "application_uid": application_uid,
                    "transaction_id": transaction_id,
                    "payment_amount": application.quote_terms["due_at_signing"],
                    "fees": None
                }
                
                db_session.execute(sql_text, params)
                db_session.commit()
            except Exception as e:
                db_session.rollback()
                print(f"An error occurred: {e}")
            finally:
                db_session.close()

                body_data_status = {
                    "uid": application_uid,
                    "status": "pendingApproval"
                }
                print(f"Updating application status to pendingApproval")
                print(f"Body Data: {body_data_status}")

                response = self.pavoApi.make_request("PATCH", "/application/status", body_data_status)
                print(f"Response: {response.text}")
                print(f"Response Status Code: {response.status_code}")

            return True

        else:
            raise PassthroughException(status_code=validation_response.status_code, detail="Token validation failed")

    def create_token(self, application):
        quote_number = self.get_quote_number(application)

        body_data = {
            "payer": application.insured_name,
            "emailAddress": application.email,
            "attributeValues": {
                "quoteNumber": quote_number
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
        
        headers = self.get_headers(application)
        print(f"Headers: {headers}")
        print(f"Body Data: {body_data}")

        response = self.api.make_request("POST", "/tokens", body_data, headers)
        print(f"Response: {response}")
        return response
    
    def validate_token(self, token_id):
        headers = self.get_headers()
        
        response = self.api.make_request("GET", f"/tokens/{token_id}", headers=headers)
        return response

    async def get_transaction_fees(self, amount):
        headers = self.get_headers()
        
        response = self.api.make_request("GET", f"/transactionFees?amount={amount}", headers=headers)
        print(f"Response: {response.text}")
        
        return response.json()
    
    def get_quote_number(self, application):
        if application.quote_parameters.get("provider_short_name") in ["agile", "capital", "stetson"]:
            quote_number = application.external_identifiers["QuoteNumber"]
          
        return quote_number
    
    def get_headers(self, application = None):
        if self.impersonationKey is None:
            key = "EPAY_"+application.quote_parameters.get("provider_short_name").upper()+"_KEY"
            self.impersonationKey = os.environ.get(key)
        
        headers = {
            "impersonationAccountKey": self.impersonationKey
        }
        
        return headers
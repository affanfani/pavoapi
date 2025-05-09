from datetime import datetime
import random
import os

from fastapi import Request

from app.schemas.payment import AccountDetailsResponseDTO, PayeeResponseDTO, PaymentRequestDTO, PaymentResponseDTO, PolicyHolderResponseDTO, makePaymentRequestDTO, postPaymentRequestDTO
from app.utils.exceptions import PassthroughException
from app.utils.pavo_api import PavoAPI
from app.models.accepted_quotes import AcceptedQuote
from app.models.payments import Payment
from app.models.agencies import Agency
from app.models.agency_users import AgencyUser
from app.models.users import User
from app.utils.strings import generate_uid
from app.utils.aws import generate_presigned_url
from sqlalchemy.orm.session import Session
from sqlalchemy import text, and_
class PaymentService:
    
    def __init__(self, application_uid = None, db: Session = None):
        self = self
        self.application_uid = application_uid
        self.api = PavoAPI()

    async def get_payment(self, payment_uid, db: Session):
        payment = db.query(Payment).filter(Payment.payment_uid == payment_uid).first()

        payee_dto = PayeeResponseDTO(
            payment_type=payment.payment_type,
            category=payment.category,
            transaction=payment.transaction,
            transaction_type=payment.transaction_type,
            company_name=payment.company_name,
            contact_name=payment.contact_name,
            contact_email=payment.contact_email,
            phone_number=payment.phone_number
        )

        policy_holder_dto = PolicyHolderResponseDTO(
            insured_name=payment.insured_name,
            policy_number=payment.policy_number,
            carrier_name=payment.carrier_name,
            coverage_type=payment.coverage_type,
            address=payment.policy_holder_address,
            city=payment.policy_holder_city,
            state=payment.policy_holder_state,
            zip=payment.policy_holder_zip_code,
            email=payment.policy_holder_email,
            effective_date=payment.policy_effective_date
        )

        account_details_dto = AccountDetailsResponseDTO(
            accounting_number=payment.account_number,
            memo=payment.memo,
            payment_amount=payment.payment_amount,
            due_date=payment.due_date,
            statement_path=payment.statement_path
        )

        return PaymentResponseDTO(
            payment_uid=payment.payment_uid,
            agency_uid=payment.agency_uid,
            status=payment.status,
            payee=payee_dto,
            policy_holder=policy_holder_dto,
            description=payment.payment_description,
            account_details=account_details_dto
        )

    async def post_payment(self, payment: postPaymentRequestDTO, db: Session):
        print("Payment object: ", payment)

        payment_uid = payment.payment_uid
        payment_record = db.query(Payment).filter(Payment.payment_uid == payment_uid).first()

        payment_record.payment_date = datetime.now()
        if payment.payment_method == "CC":
            payment_record.payment_method = "cc"
            payment_record.payment_fees = float(payment_record.payment_amount) * 0.03
        elif payment.payment_method == "ACH":
            payment_record.payment_method = "ach"
            payment_record.payment_fees = 5
        payment_record.payment_transaction_id = random.randint(100000, 999999)
        payment_record.payment_token_id = generate_uid("")

        payment_record.status = "completed"

        db.commit()  

        return True
    
    async def get_payment_information(self, custom_amount, db: Session):
        url = "/payments/" + self.application_uid + f"?custom_amount={custom_amount}"

        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            data = response.json()
            data['pfa_signed'] = True
            agency_uid = data["agency"]["uid"]
            agency_logo = (
                db.query(Agency.logo_url)
                .filter(Agency.agency_uid == agency_uid, Agency.deleted_at.is_(None))
                .first()
            )
            if agency_logo and agency_logo.logo_url:
                logo_url = await generate_presigned_url(agency_logo.logo_url)
            else:
                logo_url = None

            data["agency"]["logo_url"] = logo_url
            quotes = data["payment_details"]["quotes_info"]
            for quote in quotes:
                if quote["endorsementUid"] is None:
                    data["pfa_original_url"] = quote["pfa"]
                    break
            
            for quote in quotes:
                dp_collected = (
                    db.query(AcceptedQuote.dp_collected)
                    .filter(
                        AcceptedQuote.application_uid == self.application_uid,
                        AcceptedQuote.quote_uid == quote["quoteUid"],
                        AcceptedQuote.deleted_at == None
                    )
                    .order_by(AcceptedQuote.created_at.desc())
                    .first()
                )
                if dp_collected is None:
                    dp_collected = 0
                data["dp_collected"] = dp_collected
                break
            
            for quote in quotes:
                accepted_quote = db.query(AcceptedQuote).filter(
                    AcceptedQuote.application_uid == self.application_uid,
                    AcceptedQuote.quote_uid == quote["quoteUid"],
                    AcceptedQuote.deleted_at == None).order_by(AcceptedQuote.created_at.desc()).first()
                
                if accepted_quote and accepted_quote.pfa_signed == 0 and accepted_quote.insured_signature_id is None:
                    data["pfa_signed"] = False
                    data["quote_uid_to_sign"] = quote["quoteUid"]
                    data["pfa_url"] = quote["pfa"]
                    break

            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    async def get_payment_history(self, db: Session):
        url = "/payments/payment_history/" + self.application_uid

        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    async def get_payments(self, agency_uid, db: Session):
        payments = db.query(Payment).filter(Payment.agency_uid == agency_uid).all()
        return payments
 
    async def make_payment(self, payment: PaymentRequestDTO, request: Request, db: Session, phoenix_db: Session):
        application_uid = payment.application_uid
        
        url = "/payments/"

        body_data = payment.model_dump()

        application_query = """
            SELECT agency_uid, broker_email
            FROM applications
            WHERE application_uid = :application_uid;
        """

        application_record = phoenix_db.execute(
            text(application_query), {"application_uid": application_uid}
        )
        application_result = application_record.mappings().first()

        broker_email = application_result["broker_email"]
        agency_uid = application_result["agency_uid"]

        result = (
            db.query(User.id, User.mails_flag)
            .join(AgencyUser, User.id == AgencyUser.user_id)
            .join(Agency, Agency.id == AgencyUser.agency_id)
            .filter(Agency.agency_uid == agency_uid)
            .filter(User.email == broker_email)
            .filter(Agency.deleted_at.is_(None))
            .filter(User.deleted_at.is_(None))
            .filter(AgencyUser.deleted_at.is_(None))
            .first()
        )

        user_id = result.id
        flag = result.mails_flag

        # Add unsubscribe link to body data
        unsubscribe_link = (
            os.environ.get("PORTAL_API_URL") + f"/api/v1/unsubscribe/mails/{user_id}"
        )
        body_data["unsubscribe_link"] = unsubscribe_link
        body_data["mails_flag"] = flag

        userIp = request.headers.get("X-User-IP")
        print(f"User IP: {userIp}")
        
        # Make the POST request
        response = self.api.make_request("POST", url, body_data, userIp)

        if response.status_code == 200:
            return response
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    async def make_payment_api(self, payment: makePaymentRequestDTO, db: Session):
        payment_uid = generate_uid("pay")
        payment_attributes = {
            'payment_uid': payment_uid,
            'agency_uid': payment.agency_uid,
            'payment_type': payment.payee_data.payment_type,
            'category': payment.payee_data.category,
            'transaction': payment.payee_data.transaction,
            'transaction_type': payment.payee_data.transaction_type,
            'company_name': payment.payee_data.company_name,
            'contact_name': payment.payee_data.contact_name,
            'contact_email': payment.payee_data.contact_email,
            'phone_number': payment.payee_data.phone_number,
            'insured_name': payment.policy_holder_data.name_insured,
            'policy_number': payment.policy_holder_data.policy_number,
            'carrier_name': payment.policy_holder_data.carrier_name,
            'coverage_type': payment.policy_holder_data.coverage_type,
            'policy_holder_address': payment.policy_holder_data.address.address1,
            'policy_holder_city': payment.policy_holder_data.address.city,
            'policy_holder_state': payment.policy_holder_data.address.state,
            'policy_holder_zip_code': payment.policy_holder_data.address.zip_code,
            'policy_holder_email': payment.policy_holder_data.email,
            'policy_effective_date': payment.policy_holder_data.effective_date,
            'payment_description': payment.policy_holder_data.description,
            'account_number': payment.payment_details.accounting_number,
            'memo': payment.payment_details.memo,
            'payment_amount': payment.payment_details.payment_amount,
            'due_date': payment.payment_details.due_date,
            'statement_path': await generate_presigned_url(payment.payment_details.statement)
        }

        print("Payment object: ", payment_attributes)
        payment_obj = Payment(**payment_attributes)
        db.add(payment_obj)
        db.commit()
        return {
            'payment_uid': payment_obj.payment_uid
        }

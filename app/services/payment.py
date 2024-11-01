from app.schemas.payment import PaymentRequestDTO
from app.utils.exceptions import PassthroughException
from app.utils.pavo_api import PavoAPI
from app.models.accepted_quotes import AcceptedQuote

from app.services.email_service_pfa import EmailServicePfa

from app.utils.aws import generate_presigned_url



class PaymentService:
    
    def __init__(self, application_uid = None):
        self = self
        self.application_uid = application_uid
        self.api = PavoAPI()

    async def get_payment_information(self, custom_amount, db):
        url = "/payments/" + self.application_uid + f"?custom_amount={custom_amount}"

        accepted_quote = db.query(AcceptedQuote).filter(AcceptedQuote.application_uid == self.application_uid).first()
        
        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            data = response.json()
            data['pfa_signed'] = accepted_quote.pfa_signed
            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
    
    async def make_payment(self, payment: PaymentRequestDTO):
        url = "/payments/"

        body_data = payment.model_dump()
        print("body_data",body_data)
        
        # Make the POST request
        response = self.api.make_request("POST", url, body_data)

        if response.status_code == 200:
    # Parse the response once
            response_data = response.json()
    
            pfa_signed = response_data.get("pfa_signed")
            quote_uid = response_data.get("quote_uid")
            print("pfa_signed",pfa_signed)
            print("quote_uid",quote_uid)

            if pfa_signed: 
                message_body = "Please find a signed PFA for activation."
                email_service = EmailServicePfa()

                presigned_url = await generate_presigned_url(f"FinanceAgreement_{quote_uid}_signed.pdf")

                await email_service.send_signed_pfa_email(payment.application_uid, quote_uid, message_body, presigned_url)

            return True
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
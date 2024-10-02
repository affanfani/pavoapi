from app.schemas.payment import PaymentRequestDTO
from app.utils.exceptions import PassthroughException
from app.utils.pavo_api import PavoAPI
from app.models.accepted_quotes import AcceptedQuote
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
        
        # Make the POST request
        response = self.api.make_request("POST", url, body_data)

        if response.status_code == 200:
            return response
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
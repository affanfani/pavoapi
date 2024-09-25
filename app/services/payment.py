from app.schemas.payment import PaymentRequestDTO
from app.utils.exceptions import PassthroughException
from app.utils.pavo_api import PavoAPI

class PaymentService:
    
    def __init__(self, application_uid = None):
        self = self
        self.application_uid = application_uid
        self.api = PavoAPI()

    async def get_payment_information(self, custom_amount):
        url = "/payments/" + self.application_uid + f"?custom_amount={custom_amount}"

        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            return response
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
import os
from app.utils.email import EmailQueue
from app.utils.pavo_api import PavoAPI
from app.templates.send_signed_pfa_link import generate_signed_pfa_email_body

class EmailServicePfa:
    def __init__(self):
        self.email_queue = EmailQueue()
        self.api = PavoAPI()

        # Define a dictionary for provider email mappings, handling missing variables
        self.provider_email_map = {
            'capital': os.getenv('CAPITAL_PFA_EMAIL').split(','),
            'agile': os.getenv('AGILE_PFA_EMAIL').split(','),
            'stetson': os.getenv('STETSON_PFA_EMAIL').split(',')
        }

    async def send_signed_pfa_email(self, application_uid, quoteNumber, message_body, presigned_url):
        # Define the API URL based on the quote number
        url = f"/quotes/{quoteNumber}/provider"
        
        # Attempt to make the API request
        response = self.api.make_request("GET", url)

        if response.status_code == 200:
            provider_data = response.json()
            provider_name = provider_data.get("provider_name").lower()


            if provider_name in self.provider_email_map:
                to_email = self.provider_email_map.get(provider_name)

                for email in to_email:
                    email_body = generate_signed_pfa_email_body(quoteNumber, message_body, presigned_url)

                    # Prepare email parameters
                    subject = f"Signed PFA for Quote {quoteNumber}"
                    # Send the email
                    self.email_queue.send_message(email.strip(), subject, email_body)
            else:
                print("Provider name is missing or unrecognized in the response.")
        else:
            print(f"Failed to retrieve provider data with status code: {response.status_code}")

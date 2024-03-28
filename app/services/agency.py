import requests
import os

from app.schemas.agency import AgencyRequestDTO, convert_request_to_response
from app.utils.exceptions import PassthroughException

class AgencyService:
    
    def __init__(self):
        self = self

    def create(self, agency: AgencyRequestDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/agency"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        body_data = {
            "name": agency.agencyData.name,
            "addresses": {
                "business": {
                    "address1": agency.agencyData.address.address1,
                    "address2": agency.agencyData.address.address2,
                    "city": agency.agencyData.address.city,
                    "state": agency.agencyData.address.state,
                    "zip": agency.agencyData.address.zip
                }
            },
            "contact": {
                "name": agency.agencyData.agent.name,
                "phone": agency.agencyData.agent.phone,
                "email": agency.agencyData.agent.email
            }
        }

        print(f"Creating agency with data: {body_data}")
        print(f"Making POST request to: {url}")
        print(f"Headers: {headers}")
       
        # Make the POST request
        response = requests.post(url, headers=headers, json=body_data)

        print(f"Response: {response.text}")
        print(f"Status Code: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            return convert_request_to_response(agency, data["uid"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, f"Failed to create agency, PAVO API Response: {response.text}")

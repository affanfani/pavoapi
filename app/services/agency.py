import requests
import os

from app.schemas.agency import AgencyDataDTO, convert_request_to_response
from app.utils.exceptions import PassthroughException

from app.utils.airtable import AirTable

class AgencyService:
    
    def __init__(self):
        self = self

    def create(self, agency: AgencyDataDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/agency"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        body_data = {
            "name": agency.name,
            "addresses": {
                "business": {
                    "address1": agency.address.address1,
                    "address2": agency.address.address2,
                    "city": agency.address.city,
                    "state": agency.address.state,
                    "zip": agency.address.zip
                }
            },
            "contact": {
                "name": agency.agent.name,
                "phone": agency.agent.phone,
                "email": agency.agent.email
            }
        }

        # Make the POST request
        response = requests.post(url, headers=headers, json=body_data)

        if response.status_code == 200:
            data = response.json()

            airTable = AirTable(os.environ.get("AIRTABLE_ACCESS_TOKEN"), os.environ.get("AIRTABLE_BASE_ID"), "Agents")
            recordData = {
                "Email": agency.agent.email, 
                "Name": agency.agent.name,  
                "Type": "Admin",
                "UID": data["uid"], 
                "Insurance Company": agency.name,
                "LicenseNo": agency.license,
                "LicenseState": agency.licenseState,
                "Address": agency.address.address1,
                "City": agency.address.city,
                "State": agency.address.state,
                "Zip": agency.address.zip,
                "Phone": agency.agent.phone,
                "YearsInBusiness": agency.yearsInBusiness,
                "Employees": agency.employees,
                "AnnualVolume": agency.annualVolume,
                "AnnualPremiums": agency.annualPremium,
                "OptIn": True if agency.opt == "In" else False,
                "OptOut": True if agency.opt == "Out" else False,
            }
            
            airResponse = airTable.create_record(recordData)
            
            return convert_request_to_response(agency, data["uid"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, f"Failed to create agency, PAVO API Response: {response.text}")

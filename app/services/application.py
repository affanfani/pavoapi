import requests, os, json

from app.schemas.application import ApplicationRequestDTO, create_application_response, list_applications_response
from app.utils.exceptions import PassthroughException

from app.utils.pavo_api import PavoAPI
from app.utils.airtable import AirTable

class ApplicationService:
    
    def __init__(self):
        self = self
        self.api = PavoAPI()

    # ==============================================================================
    # Create an application
    # ==============================================================================
    
    def create(self, application: ApplicationRequestDTO, session_data):

        body_data = create_application_body_data(application)
        body_data_json = json.dumps(body_data)

        airTable = AirTable("Applications")
        recordData = {
            "applicationUID": "", 
            "application": body_data_json,
            "response": "",
            "broker_email": session_data.email,
            "custom_guid": ""  
        }

        airResponse = airTable.create_record(recordData)
        body_data["customGUID"] = airResponse["id"]

        # Make the POST request
        response = self.api.make_request("POST", "/application", body_data)

        if response.status_code == 200:
            data = response.json()

            recordData["applicationUID"] = data["uid"]
            recordData["response"] = response.text
            recordData["custom_guid"] = airResponse["id"]
            airTable.update_record(airResponse["id"], recordData)

            return create_application_response(application, data["uid"], data["quotes"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to create application, PAVO API Response: {response.text}")
        
    # ==============================================================================
    # Create an application
    # ==============================================================================
    
    def update(self, application_uid, application: ApplicationRequestDTO):

        body_data = create_application_body_data(application, application_uid)

        # Make the PUT request
        response = self.api.make_request("PATCH", "/application", body_data)

        if response.status_code == 200:
            data = response.json()
            return create_application_response(application, data["uid"], data["quotes"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to update application, PAVO API Response: {response.text}")

    # ==============================================================================
    # Get detail of an application
    # ==============================================================================
    
    def get_application(self, application_uid: str):
        
        url = "/application/" + application_uid + "/"

        # Make the GET request
        response = self.api.make_request("GET", url)

        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to list applications, PAVO API Response: {response.text}")
    
    # ==============================================================================
    # Get all applications for an Agency
    # ==============================================================================
    
    def list_applications(self, agency_uid: str, skip: int = 0, limit: int = 15):
        
        url = "/applications/?agency_uid=" + agency_uid

        body_data = {
            "partnerUID": os.environ.get("PAVO_API_PARTNER"),
            "agencyUID": agency_uid,
        }
        # Make the GET request
        response = self.api.make_request("GETB", url, body_data)

        if response.status_code == 200:
            data = response.json()
            return list_applications_response(agency_uid, data["applications"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to list applications, PAVO API Response: {response.text}")
        

def create_application_body_data(application: ApplicationRequestDTO, application_uid: str = None):
    
    body_data = {
        "partnerUID": os.environ.get("PAVO_API_PARTNER"),
        "agencyUID": application.agency_uid,
        "brokerSignatureEmail": application.broker_signature_email,
        "type": application.type,
        "insured": {
            "name": application.insured.name,
            "addresses": {
                "business": {
                    "address1": application.insured.address.address1,
                    "city": application.insured.address.city,
                    "state": application.insured.address.state,
                    "zip": application.insured.address.zip
                },
                "riskMatchesBusinessAddress": True
            },
            "contact": {
                "name": application.insured.contact.name,
                "phone": application.insured.contact.phone,
                "email": application.insured.contact.email
            }
        },
        "policies": []
    }

    if application_uid is not None:
        body_data["uid"] = application_uid

    for policy in application.policies:
        policy_data = {
            "carrier": {
                "uid": policy.carrier.uid
            },
            "intermediaries": [],
            "policyNumber": policy.policy_number,
            "lob": policy.lob,
            "policyTerm": policy.policy_term,
            "effectiveDate": policy.effective_date,
            "expirationDate": policy.expiration_date,
            "premium": policy.premium,
            "fees": [],
            "minimumEarnedPercent": policy.minimum_earned_percent,
            "daysToCancel": policy.days_to_cancel,
            "hasShortRateTerms": policy.has_short_rate_terms,
            "hasFilings": policy.has_filings,
            "customGUID": policy.custom_guid
        }

        for fee in policy.fees:
            policy_data["fees"].append({
                "type": fee.type,
                "amount": fee.amount
            })
        
        for intermediary in policy.intermediaries:
            policy_data["intermediaries"].append({
                "uid": intermediary.uid,
                "placement": intermediary.placement
            })

        body_data["policies"].append(policy_data)

    return body_data
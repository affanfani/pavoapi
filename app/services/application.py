import requests
import os

from app.schemas.application import ApplicationRequestDTO, ApplicationListRequestDTO, create_application_response, list_applications_response
from app.utils.exceptions import BadRequestException

class ApplicationService:
    
    def __init__(self):
        self = self

    def create(self, application: ApplicationRequestDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/application"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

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

        # Make the POST request
        response = requests.post(url, headers=headers, json=body_data)

        if response.status_code == 200:
            data = response.json()
            return create_application_response(application, data["uid"], data["quotes"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return BadRequestException(f"Failed to create application, PAVO API Response: {response.text}")

    def list_applications(self, agency: ApplicationListRequestDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/applications"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        body_data = {
            "partnerUID": os.environ.get("PAVO_API_PARTNER"),
            "agencyUID": agency.agency_uid,
        }

        # Make the GET request
        response = requests.get(url, headers=headers, json=body_data)

        if response.status_code == 200:
            data = response.json()
            return list_applications_response(agency, data["applications"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return BadRequestException(f"Failed to list applications, PAVO API Response: {response.text}")
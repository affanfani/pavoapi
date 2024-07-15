import requests, os, json
from datetime import datetime, timedelta

from app.schemas.application import ApplicationRequestDTO, ApplicationResponseDTO, ApplicationsResponseDTO
from app.services.auth import AuthService
from app.utils.exceptions import PassthroughException

from app.utils.pavo_api import PavoAPI
from app.utils.airtable import AirTable
from app.utils.slack import Slack

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class ApplicationService:
    
    def __init__(self):
        self = self
        self.api = PavoAPI()

    # ==============================================================================
    # Create an application
    # ==============================================================================
    
    def create(self, application: ApplicationRequestDTO, session_data):

        application_uid = application.uid if application.is_endorsement == True else None

        recordData = {
            "applicationUID": "", 
            "response": ""
        }

        if application.is_endorsement == True:
            airTable = AirTable("Endorsements")
            body_data = self.create_endorsement_body_data(application, application_uid)
            body_data_json = json.dumps(body_data)
            recordData["endorsement"] = body_data_json
            recordData["applicationUID"] = application.uid
        else:
            airTable = AirTable("Applications")
            body_data = self.create_application_body_data(application, application_uid)
            body_data["broker_email"] = session_data.email
            body_data_json = json.dumps(body_data)
            recordData["application"] = body_data_json
            recordData["broker_email"] = session_data.email
            recordData["custom_guid"] = ""

        airResponse = airTable.create_record(recordData)
        
        body_data["customGUID"] = airResponse["id"]

        # Make the POST request
        response = self.api.make_request("POST", "/application", body_data)

        if response.status_code == 200:
            data = response.json()

            recordData["applicationUID"] = data["uid"]
            recordData["response"] = response.text
            
            if application.is_endorsement == True:
                airTable = AirTable("Endorsements")
            else:
                recordData["custom_guid"] = airResponse["id"]
                airTable = AirTable("Applications")

                slack_util = Slack()
                slack_message = f"New Application Created: {application.insured.name} ({application.agency_uid})"
                slack_util.send_message(slack_message, "#portal-new-applications")
            
            airTable.update_record(airResponse["id"], recordData)

            if application.is_endorsement == True:
                return create_endorsement_response(application, data["policies"])
            else:
                return create_application_response(application, data["uid"], data["quotes"])
            
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to create application, PAVO API Response: {response.text}")
        
    # ==============================================================================
    # Update an application
    # ==============================================================================
    
    def update(self, application_uid, application: ApplicationRequestDTO):

        body_data = self.create_application_body_data(application, application_uid)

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

            response_data = modify_application_response(data)

            return response_data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to get applications, PAVO API Response: {response.text}")
        
    # ==============================================================================
    # Send quotes to the insured
    # ==============================================================================
    
    def send_quotes(self, application_uid: str, email: str):
        
        url = "/send_quotes/" + application_uid + "/"

        body_data = {
            "email": email,
        }

        # Make the GET request
        response = self.api.make_request("POST", url, body_data)

        if response.status_code == 200:
            return response
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to get applications, PAVO API Response: {response.text}")
        
    # ==============================================================================
    # Accept a quote
    # ==============================================================================
    
    def accept_quote(self, quote_uid: str):
        
        url = "/accept/"

        body_data = {
            "uid": quote_uid,
        }

        # Make the GET request
        response = self.api.make_request("POST", url, body_data)

        if response.status_code == 204:
            slack_util = Slack()
            slack_message = f"Quote Accepted: {quote_uid}"
            slack_util.send_message(slack_message, "#portal-accepted-quotes")

            return response
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to get applications, PAVO API Response: {response.text}")
    
    # ==============================================================================
    # Get all applications for an Agency
    # ==============================================================================
    
    def list_applications(self, agency_uid: str, offset: int = 0, limit: int = 100, count: bool = False, search: str ="", status:str ="", provider:str = "", session_data = None):
        
        url = "/applications/?agency_uid=" + agency_uid

        # Set the filters
        filters = {}
        if search != "":
            filters["search"] = search
        if status != "": 
            if status == "intentToCancel":
                filters["status"] = "intent_to_cancel"
            elif status == "quoteSelected":
                filters["status"] = "created"
            elif status == "latePayment":
                filters["status"] = "late_payment"
            elif status == "insuredSigned":
                filters["status"] = "insured_signed"
            else: filters["status"] = status
        if provider != "":
            filters["provider"] = provider

        # set the body data
        body_data = {
            "partnerUID": os.environ.get("PAVO_API_PARTNER"),
            "agencyUID": agency_uid,
            "limit": limit,
            "offset": offset,
            "count": count,
            "filter": filters
        }

        auth_service = AuthService()
        if auth_service.is_admin(session_data.email) == False:
            body_data["broker_email"] = session_data.email
        
        # Make the GET request
        response = self.api.make_request("GETB", url, body_data)

        if response.status_code == 200:
            data = response.json()
            return list_applications_response(agency_uid, data["applications"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to list applications, PAVO API Response: {response.text}")
        

    def create_application_body_data(self, application: ApplicationRequestDTO, application_uid: str = None):
        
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
        
        if application.is_endorsement is not None:
            body_data["isEndorsement"] = application.is_endorsement

        for policy in application.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            expiration_date = effective_date.replace(year=effective_date.year + policy.policy_term // 12, month=effective_date.month + policy.policy_term % 12)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            
            policy_data = {
                "carrier": {
                    "uid": policy.carrier_uid
                },
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "lob": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "auditablePolicy": policy.auditable_policy,
                "customGUID": policy.custom_guid
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.policyFee
                },
                "policyFee": {
                    "amount": policy.fees.taxStampFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append({
                "uid": policy.intermediary_uid,
                "placement": 1
            }) 

            body_data["policies"].append(policy_data)

        return body_data
    
    def create_endorsement_body_data(self, application: ApplicationRequestDTO, application_uid: str = None):
        
        response = self.get_application(application_uid)
        
        body_data = {
            "uid": application_uid,
            "partnerUID": os.environ.get("PAVO_API_PARTNER"),
            "agencyUID": application.agency_uid,
            "brokerSignatureEmail": response["brokerSignatureEmail"],
            "type": response["type"],
            "isEndorsement": True,
            "policies": []
        }

        for policy in application.policies:
            response_policy = get_policy_by_lob(response["policies"], policy.lob_uid)
            
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            expiration_date = response_policy["expirationDate"]
            
            policy_data = {
                "carrier": {
                    "uid": response_policy["carrierUID"]
                },
                "intermediaries": [],
                "lob": policy.lob_uid,
                "effectiveDate": effective_date.isoformat()[:10],
                "expirationDate": expiration_date,
                "premium": policy.premium,
                "description": policy.description,
                "fees": {},
            }

            if hasattr(policy_data, "intermediaries"):
                policy_data["intermediaries"] = [{"uid": response_policy["intermediaryUID"]}]

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.policyFee
                },
                "policyFee": {
                    "amount": policy.fees.taxStampFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }
            
            body_data["policies"].append(policy_data)

        return body_data

def get_policy_by_lob(policies, lob_uid):
        
        for policy in policies:
            if policy["lobUID"] == lob_uid:
                return policy
        
        return None

# Functions to convert a request DTO to a response DTO
# ===================================================================================================
    
def create_application_response(request_dto: ApplicationRequestDTO, application_uid: str, quotes: list) -> ApplicationResponseDTO:
    
    response_data = request_dto.model_dump()
    response_data["uid"] = application_uid
    response_data["quotes"] = quotes
    
    response_dto = ApplicationResponseDTO.model_validate(response_data)
    return response_dto

def create_endorsement_response(request_dto: ApplicationRequestDTO, policies: list) -> ApplicationResponseDTO:
    
    response_data = request_dto.model_dump()
    response_data["policies"] = policies

    data = modify_application_response(response_data)

    response_dto = ApplicationResponseDTO.model_validate(data)
    return response_dto

def list_applications_response(agency_uid: str, applications: list) -> ApplicationsResponseDTO:
   
    response_data = {}
    response_data["agency_uid"] = agency_uid

    for application in applications:
        status = "created"
        if application["status"]["cancelled"] == True:
            status = "cancelled"
        elif application["status"]["intentToCancel"] == True:
            status = "intentToCancel"
        elif application["status"]["latePayment"] == True:
            status = "latePayment"
        elif application["status"]["activated"] == True:
            status = "activated"
        elif application["status"]["insuredSigned"] and application["status"]["brokerSigned"] == True:
            status = "completed"
        elif application["status"]["quoteSelected"] == True:
            status = "quoteSelected"
        
        application.pop("status")
        application["status"] = status

    response_data["applications"] = applications

    response_dto = ApplicationsResponseDTO.model_validate(response_data)
    return response_dto

def modify_application_response(data):
    
    body_data = data

    if "insured" in body_data and body_data["insured"] is not None:
        body_data["insured"]["address"] = body_data["insured"]["addresses"]["business"]
        body_data["insured"].pop("addresses", None)

    agreementStatus = body_data.get("agreementStatus", None)
    
    # Status name change
    if agreementStatus is None:
        body_data["status"] = "created"
    elif agreementStatus == "cancelled":
        body_data["status"] = "cancelled"
    elif agreementStatus == "intent_to_cancel":
        body_data["status"] = "intentToCancel"
    elif agreementStatus == "late_payment":
        body_data["status"] = "latePayment"
    elif agreementStatus == "activated":
        body_data["status"] = "activated"
    elif agreementStatus == "completed":
        body_data["status"] = "completed"
    elif agreementStatus == "insured_signed":
        body_data["status"] = "insuredSigned"
    else:
        body_data["status"] = "quoteSelected"
    body_data.pop("agreementStatus", None)
    
    for policy in body_data["policies"]:
        
        policy["lobUID"] = policy["lob"]
        policy.pop("lob", None)

        carrier = policy["carrier"]
        policy["carrierUID"] = carrier["uid"]
        policy.pop("carrier", None)

        intermediaries = policy.get("intermediaries", None)
        if intermediaries is not None:
            if intermediaries[0]:
                policy["intermediaryUID"] = intermediaries[0]["uid"] if len(intermediaries) > 0 else None
                policy.pop("intermediaries", None)
        
        policy_fee = policy["fees"]["policyFee"]["amount"] if "policyFee" in policy["fees"] else 0
        tax_stamp_fee = policy["fees"]["taxStampFee"]["amount"] if "taxStampFee" in policy["fees"] else 0
        broker_fee = policy["fees"]["brokerFee"]["amount"] if "brokerFee" in policy["fees"] else 0

        fees = {
            "policyFee": policy_fee,
            "taxStampFee": tax_stamp_fee,
            "brokerFee": broker_fee
        }
        
        policy["fees"] = fees
    
    return body_data
        

def get_applications_by_status(self):

    db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
    engine = create_engine(db_url)
    Session = sessionmaker(bind=engine)
    db_session = Session()

    sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email ORDER BY created_at DESC LIMIT 1")
    response = db_session.execute(sql_text, {"email": login.email, "referral": login.referral}).fetchone()

    db_session.commit()
    db_session.close()

    return
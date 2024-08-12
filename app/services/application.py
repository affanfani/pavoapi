import requests, os, json, fitz
from datetime import datetime, timedelta
from types import SimpleNamespace
from PIL import Image

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.users import User
from app.schemas.application import ApplicationRequestDTO, ApplicationResponseDTO, ApplicationsResponseDTO

from app.models.accepted_quotes import AcceptedQuote
from app.models.signatures import Signature

from app.services.auth import AuthService

from app.utils.exceptions import PassthroughException
from app.utils.pavo_api import PavoAPI
from app.utils.airtable import AirTable
from app.utils.slack import Slack
from app.utils.aws import download_from_s3, upload_file

class ApplicationService:
    
    def __init__(self, db: Session):
        self.db = db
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
                return self.create_endorsement_response(application, data["policies"])
            else:
                return self.create_application_response(application, data["uid"], data["quotes"])
            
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
            return self.create_application_response(application, data["uid"], data["quotes"])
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

            response_data = self.modify_application_response(data)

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
    
    def accept_quote(self, quote_uid: str, session_data: SimpleNamespace):
        
        url = "/accept/"

        body_data = {
            "uid": quote_uid,
        }

        # Make the GET request
        response = self.api.make_request("POST", url, body_data)

        print(f"Response: {response.status_code}")
        if response.status_code == 204:
            slack_util = Slack()
            slack_message = f"Quote Accepted: {quote_uid}"
            slack_util.send_message(slack_message, "#portal-accepted-quotes")

            signature = self.db.query(Signature).filter(Signature.email == session_data.email).first()
            
            sql_text = text("SELECT application_uid FROM funnel.quote WHERE quote_uid = :quote_uid")
            quote = self.db.execute(sql_text, {"quote_uid": quote_uid}).fetchone()

            print(f"Application UID: {quote.application_uid}")
                        
            accepted_quote_data = {
                "application_uid": quote.application_uid,
                "quote_uid": quote_uid,
                "broker_signature_id": signature.id
            }

            accepted_quote = AcceptedQuote(**accepted_quote_data)
            self.db.add(accepted_quote)
            self.db.commit()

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
            return self.list_applications_response(agency_uid, data["applications"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            return PassthroughException(response.status_code, f"Failed to list applications, PAVO API Response: {response.text}")

    def count_applications_stats(self, applications):
        '''
        counts the status of applications.
        '''
        status_stats = {
            "activated": 0,
            "latePayment": 0,
            "intentToCancel": 0,
            "needSignatures": 0,
            "completed": 0
        }
        for application in applications:
            status = application.get("status")
            if status in ("qouteSelected", "insuredSigned", "brokerSigned"):
                status_stats["needSignatures"] += 1
            elif status in status_stats:
                status_stats[status] += 1
        return status_stats 

    def count_finance_companies_stats(self, applications):
        '''
        counts the status of finance companies.
        '''
        finance_stats = {
            "Capital Premium Financing": [0, 0, 0],
            "Agile Premium Finance": [0, 0, 0],
            "Stetson Insurance Funding": [0, 0, 0]
        }
        # maps the index of status in finance_stats lists
        status_index = {
            "activated": 0,
            "late_payment": 0,
            "pending_cancelation": 1,
            "canceled": 2
        }
        for application in applications:
            provider = application.get("provider")
            if provider not in finance_stats:
                continue    
            status = application.get("status")
            if status in status_index:
                finance_stats[provider][status_index[status]] += 1 
        return finance_stats
    
    def get_performance_stats(self, applications):
        '''
        gets the overall performance stats.
        '''
        performance_stats = {
            "total_finance_premium": 0,
            "active_loan_counts": 0
        }
        for application in applications:
            finance_premium = application.get("finance_premium", 0)
            performance_stats["total_finance_premium"] += finance_premium
        return performance_stats

    def complete_pfa(self, application_uid: str):
        application = self.get_application(application_uid)

        accepted_quote = self.db.query(AcceptedQuote).filter(AcceptedQuote.application_uid == application_uid).first()
        
        quote = application["quotes"][0]
        document_url = quote["pfa"]

        pfa_file_path = os.environ.get("LOCAL_FILE_PATH", "/tmp/")+"FinanceAgreement_"+accepted_quote.quote_uid+".pdf"
        if os.path.exists(pfa_file_path) and os.path.isfile(pfa_file_path):
            os.remove(pfa_file_path)

        download_file(document_url, pfa_file_path)
        
        broker_signature = self.db.query(Signature).filter(Signature.id == accepted_quote.broker_signature_id).first()
        insured_signature = self.db.query(Signature).filter(Signature.id == accepted_quote.insured_signature_id).first()

        broker_signature_file_name = broker_signature.signature_file
        insured_signature_file_name = insured_signature.signature_file

        broker_file_path = download_from_s3(broker_signature_file_name)
        insured_file_path = download_from_s3(insured_signature_file_name)

        positions = [
            (0, 320, 530),
            (0, 320, 690)
        ]

        output_sizes = [
            (200, 100),  
            (200, 100)   
        ]

        today = datetime.today()
        day = today.day
        month = today.strftime("%B")
        year = str(today.year)[-2:]

        day_suffix = "th"
        if 4 <= day <= 20 or 24 <= day <= 30:
            day_suffix = "th"
        else:
            day_suffix = ["st", "nd", "rd"][day % 10 - 1]

        broker_user = self.db.query(User).filter(User.email == broker_signature.email).first()
        
        text_elements = [
            (0, 48, 575, f"{day}{day_suffix}"),
            (0, 130, 575, month),
            (0, 200, 575, str(year)),
            (0, 40, 600, application["insured"]["name"]),
            (0, 40, 745, broker_user.name)
        ]

        merged_pdf_path = self.merge_pdf_with_signatures(pfa_file_path, [broker_file_path, insured_file_path], positions, output_sizes, text_elements)

        # upload merged file to S3 bucket
        upload_file(merged_pdf_path)

        # remove local files
        os.remove(pfa_file_path)
        
    def resize_image(self, image_path, output_size):
        image = Image.open(image_path)
        image = image.resize(output_size, Image.LANCZOS)
        resized_image_path = os.path.join(os.environ.get("LOCAL_FILE_PATH", "/tmp/"), f"resized_{os.path.basename(image_path)}")
        image.save(resized_image_path)
        
        return resized_image_path
    
    def merge_pdf_with_signatures(self, pdf_path, signature_paths, positions, output_sizes, text_elements):
        doc = fitz.open(pdf_path)
        
        # Insert signatures
        for sig_path, (page_num, x, y), output_size in zip(signature_paths, positions, output_sizes):
            resized_sig_path = self.resize_image(sig_path, output_size)
            page = doc[page_num]
            signature_image = Image.open(resized_sig_path)
            signature_rect = fitz.Rect(x, y, x + signature_image.width, y + signature_image.height)
            page.insert_image(signature_rect, filename=resized_sig_path)
        
        # Insert text
        for page_num, x, y, text in text_elements:
            page = doc[page_num]
            page.insert_text((x, y), text, fontsize=12, fontname="helv", fill=(0, 0, 0))

        base, ext = os.path.splitext(pdf_path)
        merged_pdf_path = f"{base}_signed{ext}"
        #merged_pdf_path = os.path.join(os.environ.get("LOCAL_FILE_PATH", "/tmp/"), "FinanceAgreement_signed.pdf")
        doc.save(merged_pdf_path)
        
        return merged_pdf_path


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

    def modify_application_response(self, data):
    
        body_data = data

        if "insured" in body_data and body_data["insured"] is not None:
            body_data["insured"]["address"] = body_data["insured"]["addresses"]["business"]
            body_data["insured"].pop("addresses", None)

        #agreementStatus = body_data.get("agreementStatus", None)
        
        #print(f"Agreement Status: {agreementStatus}")
        #body_data["status"] = "created"        
        #if agreementStatus == "cancelled":
        #    body_data["status"] = "cancelled"
        #elif agreementStatus == "intent_to_cancel":
        #    body_data["status"] = "intentToCancel"
        #elif agreementStatus == "late_payment":
        #    body_data["status"] = "latePayment"
        #elif agreementStatus == "activated":
        #    body_data["status"] = "activated"
        else:
            print("Get accepted quote")
            accepted_quote = self.db.query(AcceptedQuote).filter(AcceptedQuote.application_uid == body_data["uid"]).first()
            print(f"Accepted Quote: {accepted_quote}")
            if accepted_quote is None:
                body_data["status"] = "created"
            else:
                if accepted_quote.insured_signature_id is not None:
                    body_data["status"] = "pendingApproval"
                elif accepted_quote.broker_signature_id is not None:
                    body_data["status"] = "quoteAccepted"
        
        #body_data.pop("agreementStatus", None)
        
        policies = []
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

            policies.append(policy)
        
        body_data["policies"] = policies

        quotes = []
        for quote in body_data["quotes"]:
            if quote["providerShortName"] in ["capital", "agile", "stetson"]:
                # check if quote["agreements"] exists
                if "agreements" in quote:
                    if "unsigned" in quote["agreements"]:
                        quote["pfa"] = quote["agreements"]["unsigned"]["url"]
            
            quote.pop("agreements", None)
            quote.pop("policies", None)

            quotes.append(quote)

        body_data["quotes"] = quotes
        
        return body_data

    # Functions to convert a request DTO to a response DTO
    # ===================================================================================================
        
    def create_application_response(self, request_dto: ApplicationRequestDTO, application_uid: str, quotes: list) -> ApplicationResponseDTO:
        
        response_data = request_dto.model_dump()
        response_data["uid"] = application_uid
        response_data["quotes"] = quotes
        
        response_dto = ApplicationResponseDTO.model_validate(response_data)
        return response_dto

    def create_endorsement_response(self, request_dto: ApplicationRequestDTO, policies: list) -> ApplicationResponseDTO:
        
        response_data = request_dto.model_dump()
        response_data["policies"] = policies

        data = self.modify_application_response(response_data)

        response_dto = ApplicationResponseDTO.model_validate(data)
        return response_dto

    def list_applications_response(self, agency_uid: str, applications: list) -> ApplicationsResponseDTO:
    
        response_data = {}
        response_data["agency_uid"] = agency_uid

        response_data["applications"] = applications
        response_data["performanceStats"] = self.get_performance_stats(applications)
        response_data["applicationsStatusStats"] = self.count_applications_stats(applications)
        response_data["financeCompaniesStats"] = self.count_finance_companies_stats(applications)

        response_dto = ApplicationsResponseDTO.model_validate(response_data)
        return response_dto


def get_policy_by_lob(policies, lob_uid):
        
        for policy in policies:
            if policy["lobUID"] == lob_uid:
                return policy
        
        return None

def download_file(url, save_path):
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(save_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

        
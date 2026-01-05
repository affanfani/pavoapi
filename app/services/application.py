import requests, os, json, fitz, ast, uuid
from datetime import datetime, timedelta
from types import SimpleNamespace
from PIL import Image
from decimal import Decimal
from app.core.log import logger
from app.templates.send_insured_link_firstinsure import firstinsure_email_body

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models.users import User
from app.schemas.insured import InsuredDTO
from app.schemas.application import ApplicationRequestDTO, EndorsementRequestDTO, ApplicationResponseDTO, ApplicationsResponseDTO, AcceptQuoteDTO, ApplicationNoteCreateDTO,DeleteNoteRequest,ApplicationDisbursementDTO

from app.models.accepted_quotes import AcceptedQuote
from app.models.signatures import Signature
from app.models.users import User
from app.models.agencies import Agency
from app.templates.send_insured_link import email_body
from app.services.auth import AuthService

from app.utils.exceptions import PassthroughException, InternalException
from app.utils.pavo_api import PavoAPI
from app.utils.slack import Slack
from app.utils.aws import download_from_s3, upload_file, generate_presigned_url, upload_to_s3
from app.repository.application_repository import ApplicationRepository
from app.templates.send_attachments import generate_firstlink_email_body

from app.core.log import logger
from app.constants import constants
from app.utils.email import EmailQueue
import json


class ApplicationService:
    
    def __init__(self, db: Session = None):
        self.db = db
        self.api = PavoAPI()
        self.slack_channel_accepted_quotes = os.getenv("SLACK_CHANNEL_ACCEPTED_QUOTES")
        self.repository = ApplicationRepository(self.api)

    def generate_s3_key(self, quote_uid: str, application_uid: str = None, use_old_format: bool = False) -> str:
        """
        Generate an S3 key for storing a finance agreement file.

        This function creates a unique S3 key based on the application UID and quote UID.
        It can generate keys in two formats: old and new.

        old format: 'FinanceAgreement_{quote_uid}_signed.pdf'
        new format: 'SIGNED_PFA/{application_uid}/FinanceAgreement_{quote_uid}_signed.pdf'

        Args:
            quote_uid (str): The unique identifier for the quote.
            application_uid (str, optional): The unique identifier for the application. Required for new format.
            use_old_format (bool, optional): If True, use the old format. Defaults to False.

        Returns:
            str: The generated S3 key.

        Examples:
            >>> generate_s3_key("ABC123", "APP789")
            'SIGNED_PFA/APP789/FinanceAgreement_ABC123_signed.pdf'

            >>> generate_s3_key("XYZ789", use_old_format=True)
            'FinanceAgreement_XYZ789_signed.pdf'
        """
        if use_old_format:
            return f"FinanceAgreement_{quote_uid}_signed.pdf"
        else:
            if not application_uid:
                raise ValueError("application_uid is required for the new format")
            return f"SIGNED_PFA/{application_uid}/FinanceAgreement_{quote_uid}_signed.pdf"
    # ==============================================================================
    # Create an application
    # ==============================================================================

    def create(self, application: ApplicationRequestDTO, session_data):

        application_uid = application.uid if application.is_endorsement == True else None

        body_data = self.create_application_body_data(application, application_uid)

        body_data["broker_email"] = session_data.email
        body_data["customGuid"] = ""
        body_data["created_by"] = application.created_by

        if application.agency_data:
            body_data.update({
                "broker_email": application.agency_data["agentInfo"]["agent_email"],
                "agencyUid": application.agency_data["agencyInfo"]["agency_uid"]
            })


        response = self.api.make_request("POST", "/applications", body_data)

        if response.status_code == 200:
            data = response.json()
            details_parts = []
            
            for policy in data.get("policies", []):
                lob_name = policy.get("lobName", "N/A")
                carrier_name = (
                    policy.get("carrier", [{}])[0].get("name", "N/A")
                    if policy.get("carrier") else "N/A"
                )                
                intermediary_name = (
                    policy.get("intermediaries", [{}])[0].get("name", "N/A")
                    if policy.get("intermediaries") else "N/A"
                )    
                details_parts.append(f"LOB ({lob_name}) - Carrier ({carrier_name}) - GA ({intermediary_name})")
            
            details_str = " - ".join(details_parts)
            
            slack_util = Slack()
            slack_message = (
                f"New Application Created: {application.insured.name} ({application.agency_uid}) - " 
                f"{details_str}"
            )    
            slack_util.send_message(slack_message, "#portal-new-applications")
            
            return self.create_application_response(application, data["uid"], data["quotes"])
            
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    # ==============================================================================
    # Create an endorsement
    # ==============================================================================
    
    def create_endorsement(self, application_uid: str, endorsement: EndorsementRequestDTO, session_data = None):

        recordData = {
            "applicationUID": "", 
            "response": ""
        }

        body_data = self.create_endorsement_body_data(endorsement, application_uid)
        body_data_json = json.dumps(body_data)
        recordData["endorsement"] = body_data_json
        recordData["applicationUID"] = application_uid
        # Make the POST request
        response = self.api.make_request("POST", "/applications/" + application_uid + "/endorsement", body_data)

        if response.status_code == 200:
            data = response.json()
            provider_uid = data.get("providerUid")
            
            recordData["applicationUID"] = application_uid
            recordData["response"] = response.text

            has_broker_fee = False
            for policy in data.get("policies", []):
                broker_fee = policy.get("fees", {}).get("brokerFee", {}).get("amount", 0)
                if broker_fee > 0:
                    has_broker_fee = True
                    break

            if(provider_uid == 'prov_2oCrYhrD7UEqKb5DfYWFwXpchqJ' and has_broker_fee):
                slack_util = Slack()
                slack_message = f"New FIRST Endorsement with Broker Fees Created for application: {application_uid}"
                slack_util.send_message(slack_message, "#portal-new-applications")
            else:
                slack_util = Slack()
                slack_message = f"New Endorsement Created for application: {application_uid} that have provider_uid {provider_uid}"
                slack_util.send_message(slack_message, "#portal-new-applications")
            
            return response
            
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
    
    # ==============================================================================
    # Update an endorsement
    # ==============================================================================

    def update_endorsement(self, application_uid: str, endorsement_uid: str, endorsement: EndorsementRequestDTO, session_data = None):

        recordData = {
            "applicationUID": "",
            "endorsementUID": "",
            "response": ""
        }

        body_data = self.create_update_endorsement_body_data(endorsement, application_uid)
        body_data_json = json.dumps(body_data)
        recordData["endorsement"] = body_data_json
        recordData["applicationUID"] = application_uid
        recordData["endorsementUID"] = endorsement_uid
        # Make the POST request
        print("\n\n\n\n\n",body_data,"\n\n\n\n\n\n")
        response = self.api.make_request("PUT", f"/applications/{application_uid}/endorsement/{endorsement_uid}", body_data)
        print("\n\n\n\n\n",response,"\n\n\n\n\n\n")
        if response.status_code == 200:
            data = response.json()

            recordData["applicationUID"] = application_uid
            recordData["response"] = response.text

            slack_util = Slack()
            slack_message = f"Endorsement Updated: {endorsement_uid}"
            slack_util.send_message(slack_message, "#portal-new-applications")
            
            return response
            
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    # ==============================================================================
    # Update an application
    # ==============================================================================
    
    def update(self, application_uid, application: ApplicationRequestDTO):

        body_data = self.create_application_body_data(application, application_uid)

        # Make the PUT request
        response = self.api.make_request("PUT", "/applications", body_data)

        if response.status_code == 200:
            data = response.json()
            return self.create_application_response(application, data["uid"], data["quotes"])
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    # ==============================================================================
    # Get detail of an application
    # ==============================================================================
    
    async def get_application(self, application_uid: str):
        
        url = "/applications/" + application_uid + "/"

        # Make the GET request
        response = self.api.make_request("GET", url)

        if response.status_code == 200:
            quote_uid = (
                self.db.query(AcceptedQuote.quote_uid)
                .filter(
                    AcceptedQuote.application_uid == application_uid,
                    AcceptedQuote.deleted_at == None
                )
                .order_by(AcceptedQuote.created_at.asc()).first()
            )
            if quote_uid:
                # Try new format first
                new_s3_key = self.generate_s3_key(quote_uid[0], application_uid=application_uid)
                pfa_signed = await generate_presigned_url(new_s3_key)
                logger.info("check pfa signed url new format", extra={"pfa_signed": pfa_signed})
                
                # If new format fails, try old format
                if pfa_signed is None:
                    old_s3_key = self.generate_s3_key(quote_uid[0], use_old_format=True)
                    pfa_signed = await generate_presigned_url(old_s3_key)
                    logger.info("check pfa signed url OLD format", extra={"pfa_signed": pfa_signed})
            else:
                pfa_signed = None
            data = response.json()

            response_data = self.modify_application_response(data)
            response_data["pfa_signed"] = pfa_signed
            
            return response_data
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    # ==============================================================================
    # Send quotes to the insured
    # ==============================================================================
    
    def send_quotes(self, application_uid: str, email: str):
        
        url = "/applications/" + application_uid + "/sendquotes/"

        body_data = {
            "email": email,
        }

        # Make the GET request
        response = self.api.make_request("POST", url, body_data)

        if response.status_code == 204:
            return response
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    # ==============================================================================
    # Accept a quote
    # ==============================================================================
    
    async def accept_quote(self, application_uid: str, quote_uid: str, accepted_quote: AcceptQuoteDTO, session_data: SimpleNamespace, phoenix_db:Session):
        url = "/quotes/" + quote_uid + "/accept/"

        body_data = {
            "application_status": accepted_quote.application_status,
            "dp_collected": accepted_quote.dp_collected
        }

        # Make the GET request
        response = self.api.make_request("POST", url, body_data)

        logger.info(f"Response: {response.status_code}")
        if response.status_code == 204:
            query: str = """
            SELECT 
                p.short_name AS provider_short_name,
                i.name AS insured_name,
                g.name AS agency_name
            FROM quotes q
            JOIN applications a ON q.application_id = a.id
            JOIN insureds i ON a.insured_uid = i.insured_uid
            JOIN providers p ON q.provider_uid = p.provider_uid 
            JOIN agencies g ON a.agency_uid = g.agency_uid 
            WHERE q.quote_uid = :quote_uid
            AND a.application_uid = :application_uid;
"""
            result = phoenix_db.execute(
                text(query),
                {"quote_uid": quote_uid, "application_uid": application_uid},
            ).fetchone()

            provider_short_name, insured_name, agency_name = result

            # slack message
            slack_util = Slack()
            if accepted_quote.application_status == "quoteAccepted" and not accepted_quote.pfa_signed and not accepted_quote.dp_collected:
                slack_message = (
                    f"Quote Accepted - PAVO process: {agency_name} - {provider_short_name.title()} - ({quote_uid}) - {insured_name}"
                )
                slack_util.send_message(slack_message, self.slack_channel_accepted_quotes)
            
            elif accepted_quote.application_status == "quoteAccepted" and not accepted_quote.pfa_signed and accepted_quote.dp_collected:
                slack_message = f"Quote Accepted - Down payment collected by agency, PAVO to process signature: {agency_name} - {provider_short_name.title()} ({quote_uid}) - {insured_name}"
                slack_util.send_message(slack_message, self.slack_channel_accepted_quotes)    

            elif accepted_quote.application_status == "quoteAccepted" and accepted_quote.pfa_signed and not accepted_quote.dp_collected:
                slack_message = f"Quote Accepted PFA uploaded - PAVO to collect down payment: {agency_name} - {provider_short_name.title()} ({quote_uid}) - {insured_name}"
                slack_util.send_message(slack_message, self.slack_channel_accepted_quotes)
            
            elif accepted_quote.application_status == "pendingApproval" and accepted_quote.pfa_signed and accepted_quote.dp_collected:
                slack_message = f"Quote Accepted PFA uploaded - Down payment collected by agency: {agency_name} - {provider_short_name.title()} ({quote_uid}) - {insured_name}"
                slack_util.send_message(slack_message, self.slack_channel_accepted_quotes)

            signature = self.db.query(Signature).filter(Signature.email == session_data.email).first()
            
            accepted_quote_data = {
                "application_uid": application_uid,
                "quote_uid": quote_uid,
                "broker_signature_id": signature.id,
                "pfa_signed": accepted_quote.pfa_signed,
                "dp_collected": accepted_quote.dp_collected,
            }

            accepted_quote = AcceptedQuote(**accepted_quote_data)
            self.db.add(accepted_quote)
            self.db.commit()

            # Send Email to insured and the broker in case of success 
            await self.send_firstlink_email_notification(
                phoenix_db=phoenix_db,
                application_uid=application_uid,
                accepted_quote=accepted_quote,
                session_data=session_data
            )
           
            return response
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
    
    # ==============================================================================
    # Process a quote
    # ==============================================================================
    
    async def process_quote(self, quote_uid: str):
        url = "/quotes/" + quote_uid + "/process/"

        # Make the GET request
        response = self.api.make_request("POST", url)

        logger.info(f"Response: {response.status_code}")
        if response.status_code == 204:
            return response
        else:
            logger.error(f"Failed to process quote. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
    
    # ==============================================================================
    # Update Applcation Status
    # ==============================================================================

    async def update_application_status(self, application_uid: str, status: str):
        url = "/applications/status/"

        body_data = {
            "uid": application_uid,
            "status":status
        }

        # Make the GET request
        response = self.api.make_request("PATCH", url, body_data)

        logger.info(f"Response: {response.status_code}")
        if response.status_code == 204:

            return response
        else:
            logger.error(f"Failed to update the data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
    
    # ==============================================================================
    # Get all applications for an Agency
    # ==============================================================================
    
    def list_applications(self, agency_uid: str, offset: int = 0, limit: int = 100, count: bool = False, search: str ="", status:str ="", provider:str = "", session_data = None):
        
        url = "/applications/list"

        # Set the filters
        filters = {}
        if search != "":
            filters["search"] = search
        if status != "": 
            filters["status"] = status
        if provider != "":
            filters["provider"] = provider

        auth_service = AuthService()
        if session_data.user_role == constants.ROLE_ADMIN or auth_service.is_admin(session_data.email) == False:
            filters["broker_email"] = session_data.email

        filters["user_role"] = session_data.user_role
        
        # set the body data
        body_data = {
            "partnerUid": os.environ.get("PAVO_API_PARTNER"),
            "agencyUid": agency_uid,
            "limit": limit,
            "offset": offset,
            "count": count,
            "filter": filters
        }
        
        # Make the GET request
        response = self.api.make_request("GETB", url, body_data)

        if response.status_code == 200:
            data = response.json()
            return self.list_applications_response(agency_uid, data["applications"], count=data.get("count"))
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    # ==============================================================================
    # Get all files for an Application
    # ==============================================================================
    
    def get_application_files(self, application_uid: str):
        
        url = "/applications/" + application_uid + "/files"

        response = self.api.make_request("GET", url, use_auth=False)

        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    # ==============================================================================
    # submit application file
    # ==============================================================================
    
    async def submit_application_file(self, application_uid, file_type, file):
        
        url = "/applications/files"

        try:
            upload_response = await upload_to_s3(file)
            file_key = upload_response["fileName"]
            file_url = await generate_presigned_url(file_key)
        except Exception as e:
            logger.error(f"Failed to upload file to S3 or generate presigned URL: {str(e)}")
            raise InternalException()
        

        body = {
            "application_uid": application_uid,
            "name": file.filename,
            "type": file_type,
            "file_key": file_key,
            "url": file_url
        }

        response = self.api.make_request("POST", url, body)
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    async def get_application_file_url(self, file_key):
        try:
            file_url = await generate_presigned_url(file_key)
            return file_url
        except Exception as e:
            logger.error(f"Failed to generate presigned URL for file: {file_key}, Error: {str(e)}")
            raise InternalException()
        
    def delete_application_file(self, file_id: str):
        
        url = "/applications/files/" + str(file_id)

        response = self.api.make_request("DELETE", url)
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
    def update_application_file_type(self, file_id, file_type):

        url = "/applications/files/" + str(file_id)

        body = {
            "file_type": file_type
        }
        response = self.api.make_request("PATCH", url, body)
        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    async def get_file_presigned_url(self, application_uid: str, file_id: int):
        """
        Get a presigned URL for a file by proxying the request to phoenix.
        
        Args:
            application_uid (str): The unique identifier of the application
            file_id (int): The ID of the file to get presigned URL for
            
        Returns:
            dict: Response containing the presigned URL
            
        Raises:
            PassthroughException: If the request fails or returns non-200 status
        """
        url = f"/applications/{application_uid}/files/{file_id}/presigned-url"

        response = self.api.make_request("GET", url)

        if response.status_code == 200:
            return response.json()
        else:
            logger.error(f"Failed to get presigned URL. Status code: {response.status_code}, Response: {response.text}")
            try:
                error_detail = response.json()
            except:
                error_detail = {"detail": response.text or "Failed to get presigned URL"}
            raise PassthroughException(response.status_code, str(error_detail))

    def count_applications_stats(self, applications):
        '''
        counts the status of applications.
        '''
        status_stats = {
            "created": 0,
            "quoteAccepted": 0,
            "pendingApproval": 0,
            "activated": 0,
            "latePayment": 0,
            "intentToCancel": 0,
            "canceled": 0,
            "voided": 0,
            "completed": 0,
            "flat_cancelled": 0
        }
        for application in applications:
            status = application.get("status")
            status_stats[status] += 1

        logger.info(f"Status Stats: {status_stats}")
        return status_stats 

    def count_finance_companies_stats(self, applications):
        '''
        counts the status of finance companies.
        '''
        finance_stats = {
            "capital": [0, 0, 0],
            "agile": [0, 0, 0],
            "stetson": [0, 0, 0]
        }
        # maps the index of status in finance_stats lists
        status_index = {
            "activated": 0,
            "latePayment": 0,
            "intentToCancel": 1,
            "canceled": 2
        }
        for application in applications:
            if application.get("status") == "created":
                continue
            else:
                if len(application.get("quotes")) > 0:
                    quote = application.get("quotes")[0]
                    provider = quote.get("providerShortName")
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

    async def complete_pfa(self, application_uid: str, quote_uid: str):

        application = await self.get_application(application_uid)
        
        accepted_quote = self.db.query(AcceptedQuote).filter(
            AcceptedQuote.application_uid == application_uid,
            AcceptedQuote.quote_uid == quote_uid,
            AcceptedQuote.deleted_at == None
        ).order_by(AcceptedQuote.created_at.desc()
        ).first()

        # find quote in application["quotes"] with quote_uid
        for quote in application["quotes"]:
            if quote["uid"] == quote_uid:
                break
        
        provider_short_name = quote["providerShortName"]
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

        today = datetime.today()
        day = today.day
        month = today.strftime("%B")
        year = str(today.year)[-2:]

        day_suffix = self.get_day_suffix(day)
        
        broker_user = self.db.query(User).filter(User.email == broker_signature.email).first()
        
        if provider_short_name == 'agile':
            insured_date = f"{month} {day}{day_suffix}, {str(today.year)}"
            agent_date = accepted_quote.created_at
            day_suffix = self.get_day_suffix(agent_date.day)
            text_elements = [
                (0, 163, 710, insured_date),
                (0, 450, 710, f"{agent_date.day}{day_suffix} {agent_date.strftime('%B %Y')}"),
            ]
            positions = [
                (0, 320, 660),
                (0, 34, 660)
            ]
        elif provider_short_name == 'siuprem':
            agent_date = accepted_quote.created_at
            text_elements = [
                (0, 28, 774, str(agent_date.month)),
                (0, 56, 774, str(agent_date.day)),
                (0, 78, 774, str(agent_date.year)),
                (0, 252, 569, str(today.month)),
                (0, 279, 569, str(day)),
                (0, 301, 569, str(today.year))
            ]
            positions = [
                (0, 200, 750),
                (0, 400, 550)
            ]
        elif provider_short_name == 'FIRSTLink':
            agent_date = accepted_quote.created_at
            text_elements = [
                (0, 540, 740, f"{str(agent_date.month)}/{str(agent_date.day)}/{str(agent_date.year)[-2:]}"),
                (0, 260, 740, f"{str(today.month)}/{str(day)}/{str(year)}")
            ]
            positions = [
                (0, 320, 720),
                (0, 40, 720)
            ]
        else:
            text_elements = [
                (0, 48, 578, f"{day}{day_suffix}"),
                (0, 130, 578, month),
                (0, 200, 578, str(year)),
                (0, 40, 595, application["insured"]["name"]),
                (0, 40, 745, broker_user.name)
            ]
            
            # Positions & Sizes of Signature Images
            positions = [
                (0, 320, 720),
                (0, 320, 570)
            ]

        output_sizes = [
            (80, 25),  
            (80, 25)   
        ]
        
        merged_pdf_path = self.merge_pdf_with_signatures(pfa_file_path, [broker_file_path, insured_file_path], positions, output_sizes, text_elements)

        # Generate S3 key
        s3_key = self.generate_s3_key(quote_uid, application_uid=application_uid)

        # upload merged file to S3 bucket
        upload_file(merged_pdf_path, s3_key)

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
            "partnerUid": os.environ.get("PAVO_API_PARTNER"),
            "agencyUid": application.agency_uid,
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
        
        # Add confirmationDate if present
        if application.confirmation_date:
            body_data["confirmationDate"] = application.confirmation_date.isoformat()

        for policy in application.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            total_months = effective_date.month + policy.policy_term
            year = effective_date.year + (total_months - 1) // 12
            month = (total_months - 1) % 12 + 1
            expiration_date = effective_date.replace(year=year, month=month)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            
            policy_data = {
                "carrier": [],
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "lobUid": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "directAppointment": policy.direct_appointment,
                "auditablePolicy": policy.auditable_policy,
                "customGuid": policy.custom_guid
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.taxStampFee
                },
                "policyFee": {
                    "amount": policy.fees.policyFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append(
                {
                    "uid": policy.intermediary_uid,
                    "name": policy.intermediary.name if policy.intermediary else None,
                    "address": (
                        {
                            "address1": policy.intermediary.address.address1,
                            "city": policy.intermediary.address.city,
                            "state": policy.intermediary.address.state,
                            "zip": policy.intermediary.address.zip,
                        }
                        if policy.intermediary
                        else None
                    ),
                    "placement": 1,
                }
            )

            policy_data["carrier"].append(
                {
                    "uid": policy.carrier_uid,
                    "name": policy.carrier.name if policy.carrier else None,
                    "address": (
                        {
                            "address1": policy.carrier.address.address1,
                            "city": policy.carrier.address.city,
                            "state": policy.carrier.address.state,
                            "zip": policy.carrier.address.zip,
                        }
                        if policy.carrier
                        else None
                    ),
                    "placement": 1,
                }
            )
            body_data["policies"].append(policy_data)

        return body_data
    
    def create_endorsement_body_data(self, endorsement: EndorsementRequestDTO, application_uid: str = None):
        
        body_data = {
            "agencyUid": endorsement.agency_uid,
            "policies": []
        }

        if endorsement.is_cancelation is not None:
            body_data["isCancelation"] = endorsement.is_cancelation

        for policy in endorsement.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            total_months = effective_date.month + policy.policy_term
            year = effective_date.year + (total_months - 1) // 12
            month = (total_months - 1) % 12 + 1
            expiration_date = effective_date.replace(year=year, month=month)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            
            policy_data = {
                "carrier": [],
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "isEndorsement": policy.is_endorsement,
                "lobUid": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "directAppointment": policy.direct_appointment,
                "auditablePolicy": policy.auditable_policy,
                "customGuid": policy.custom_guid,
                "description": policy.description
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.taxStampFee
                },
                "policyFee": {
                    "amount": policy.fees.policyFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append(
                {
                    "uid": policy.intermediary_uid,
                    "name": policy.intermediary.name if policy.intermediary else None,
                    "address": (
                        {
                            "address1": policy.intermediary.address.address1,
                            "city": policy.intermediary.address.city,
                            "state": policy.intermediary.address.state,
                            "zip": policy.intermediary.address.zip,
                        }
                        if policy.intermediary
                        else None
                    ),
                    "placement": 1,
                }
            )

            policy_data["carrier"].append(
                {
                    "uid": policy.carrier_uid,
                    "name": policy.carrier.name if policy.carrier else None,
                    "address": (
                        {
                            "address1": policy.carrier.address.address1,
                            "city": policy.carrier.address.city,
                            "state": policy.carrier.address.state,
                            "zip": policy.carrier.address.zip,
                        }
                        if policy.carrier
                        else None
                    ),
                    "placement": 1,
                }
            )
            body_data["policies"].append(policy_data)

        return body_data
    
    def create_update_endorsement_body_data(self, endorsement: EndorsementRequestDTO, application_uid: str = None):
        
        body_data = {
            "agencyUid": endorsement.agency_uid,
            "policies": []
        }

        if endorsement.is_cancelation is not None:
            body_data["isCancelation"] = endorsement.is_cancelation

        for policy in endorsement.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            total_months = effective_date.month + policy.policy_term
            year = effective_date.year + (total_months - 1) // 12
            month = (total_months - 1) % 12 + 1
            expiration_date = effective_date.replace(year=year, month=month)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            
            policy_data = {
                "carrier": [],
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "isEndorsement": policy.is_endorsement,
                "lobUid": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "directAppointment": policy.direct_appointment,
                "auditablePolicy": policy.auditable_policy,
                "customGuid": policy.custom_guid,
                "description": policy.description
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.taxStampFee
                },
                "policyFee": {
                    "amount": policy.fees.policyFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append(
                {
                    "uid": policy.intermediary_uid,
                    "name": policy.intermediary.name if policy.intermediary else None,
                    "address": (
                        {
                            "address1": policy.intermediary.address.address1,
                            "city": policy.intermediary.address.city,
                            "state": policy.intermediary.address.state,
                            "zip": policy.intermediary.address.zip,
                        }
                        if policy.intermediary
                        else None
                    ),
                    "placement": 1,
                }
            )

            policy_data["carrier"].append(
                {
                    "uid": policy.carrier_uid,
                    "name": policy.carrier.name if policy.carrier else None,
                    "address": (
                        {
                            "address1": policy.carrier.address.address1,
                            "city": policy.carrier.address.city,
                            "state": policy.carrier.address.state,
                            "zip": policy.carrier.address.zip,
                        }
                        if policy.carrier
                        else None
                    ),
                    "placement": 1,
                }
            )
            body_data["policies"].append(policy_data)

        return body_data

    def modify_application_response(self, data):
        
        body_data = data

        if "insured" in body_data and body_data["insured"] is not None:
            body_data["insured"]["address"] = body_data["insured"]["addresses"]["business"]
            body_data["insured"].pop("addresses", None)

        policies = []
        for policy in body_data["policies"]:
            
            logger.debug(f"intermediaries: {policy.get('intermediaries', None)}")
            intermediaries = policy.get("intermediaries", None)
            if not intermediaries is None and len(intermediaries) > 0:
                if intermediaries[0]:
                    policy["intermediaryUid"] = intermediaries[0]["uid"] if len(intermediaries) > 0 else None
            else:
                policy["intermediaryUid"] = None

            policy.pop("intermediaries", None)
            
            logger.debug(f"fees: {policy.get('fees', None)}")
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
        # count quotes in body_data["quotes"]
        nbr_quotes = len(body_data["quotes"])

        if nbr_quotes > 0:
            for quote in body_data["quotes"]:
                if quote["providerShortName"] in ["capital", "agile", "stetson", "input1", "siuprem", "FIRSTLink"]:
                    # check if quote["agreements"] exists
                    if "agreements" in quote:
                        if "unsigned" in quote["agreements"]:
                            quote["pfa"] = quote["agreements"]["unsigned"]["url"]
                
                quote.pop("agreements", None)
                quote.pop("policies", None)

                quotes.append(quote)

        body_data["quotes"] = quotes

        if nbr_quotes > 0:
            if "paymentUrl" not in body_data and quote["providerShortName"] not in ["input1"]:
                body_data["paymentUrl"] = os.environ.get("PORTAL_URL") + "insured/dashboard/" + body_data["uid"]
        else:
            body_data["paymentUrl"] = None
        
        return body_data

    # Functions to convert a request DTO to a response DTO
    # ===================================================================================================
        
    def create_application_response(self, request_dto: ApplicationRequestDTO, application_uid: str, quotes: list) -> ApplicationResponseDTO:
        
        response_data = request_dto.model_dump()
        response_data["uid"] = application_uid
        response_data["quotes"] = quotes
        
        response_dto = ApplicationResponseDTO.model_validate(response_data)
        return response_dto

    def create_endorsement_response(self, request_dto: EndorsementRequestDTO, policies: list) -> ApplicationResponseDTO:
        
        response_data = request_dto.model_dump()
        response_data["policies"] = policies

        data = self.modify_application_response(response_data)

        response_dto = ApplicationResponseDTO.model_validate(data)
        return response_dto

    def list_applications_response(self, agency_uid: str, applications: list, count: int = None) -> ApplicationsResponseDTO:
    
        logger.debug(f"Applications: {applications}")
        
        response_data = {}
        response_data["agency_uid"] = agency_uid

        return_applications = []
        for application in applications:
            return_application = {}
            return_application["uid"] = application["uid"]
            return_application["insuredName"] = application["insured"]["name"]
            return_application["carrierName"] = None
            return_application["policyLobs"] = ", ".join([policy["lobUid"]for policy in application["policies"]if policy.get("isEndorsement") == False])
            return_application["carriers"] = ", ".join([policy["carrierUid"] for policy in application["policies"]if policy.get("isEndorsement") == False])
            return_application["provider"] = None
            return_application["brokerEmail"] = application["brokerEmail"]
            return_application["status"] = application["status"]

            total_premium = Decimal(0.0)
            for policy in application["policies"]:
                premium = Decimal(policy["premium"])
                tax_stamp_fee = Decimal(policy["fees"]["taxStampFee"]["amount"])
                policy_fee = Decimal(policy["fees"]["policyFee"]["amount"])
                broker_fee = Decimal(policy["fees"]["brokerFee"]["amount"])
            
                total_premium += premium + tax_stamp_fee + policy_fee + broker_fee
        
            return_application["premium"] = total_premium

            return_applications.append(return_application)

        response_data["applications"] = return_applications
        response_data["performanceStats"] = self.get_performance_stats(applications)
        response_data["applicationsStatusStats"] = self.count_applications_stats(applications)
        response_data["financeCompaniesStats"] = self.count_finance_companies_stats(applications)

        if count is not None:
            response_data["count"] = count

        response_dto = ApplicationsResponseDTO.model_validate(response_data)
        return response_dto

    
    def get_day_suffix(self, day):
        day_suffix = "th"
        if 4 <= day <= 20 or 24 <= day <= 30:
            day_suffix = "th"
        else:
            day_suffix = ["st", "nd", "rd"][day % 10 - 1]
        return day_suffix

    def update_application_details(self, insured_uid: str, insured_info: InsuredDTO):
        """
        Updates the details of an application for a specific insured user.
        Args:
            insured_uid (str): The unique identifier of the insured user.
            insured_info (ApplicationRequestDTO): An object containing the updated application details.
        Returns:
            dict: The updated application data if the request is successful.
        Raises:
            PassthroughException: If the API request fails, an exception is raised with the status code
                                  and response text from the API.
        """

        insured_info = insured_info.dict()
        insured_info["addresses"]["risk_matches_business_address"] = True

        response = self.api.make_request("PATCH", f"/applications/{insured_uid}", insured_info)

        if response.status_code == 200:
            data = response.json()
            return data
        else:
            logger.error(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    # ==============================================================================
    # application notes service
    # ==============================================================================    

    def get_user_by_email(self, email: str):
        return self.db.query(User).filter(User.email == email).first()      

    async def create_application_note(self, note_data: ApplicationNoteCreateDTO, email: str, roles: list):
        user = self.get_user_by_email(email)

        user_id = user.id
        name = user.name

        if note_data.is_admin:
            is_admin = True
        else:
            is_admin = False

        agency = (
            self.db.query(Agency)
            .filter(Agency.agency_uid == note_data.agency_uid)
            .first()
        )

        agency_name = agency.name if agency else None

        body_data = {
            "application_uid": note_data.application_uid,
            "text": note_data.text,
            "user_id": user_id,
            "name":name,
            "is_admin": is_admin,
            "agency_name":  agency_name,

        }
        response = self.api.make_request("POST", "/applications/notes", body_data)

        if response.status_code in [200, 204]:
            return response.json() 
        else:
            raise PassthroughException(response.status_code, response.text)


    async def get_application_notes(self, application_uid: str):
        response = self.api.make_request("GET", f"/applications/{application_uid}/notes")

        if response.status_code == 200:
            data = response.json()
            notes = data.get("notes", [])

            for note in notes:
                if note.get("is_admin"):
                    note["created_by"] = "Customer Service"
                else:
                    user = self.db.query(User).filter(User.id == note["created_by"]).first()
                    note["created_by"] = user.name if user else "Unknown User"

            return {"notes": notes}
        else:
            raise PassthroughException(response.status_code, response.text)
        

    async def delete_application_note(self, note_id: int, email:str, roles: list ):
        user = self.get_user_by_email(email)
        
        user_id = user.id
        body_data = {"user_id": user_id}

        response = self.api.make_request("DELETE", f"/applications/notes/{note_id}", body_data )
        return
    

    async def create_application_disbursement(self, disbursement_data: ApplicationDisbursementDTO, email: str):
        """
        Creates a new disbursement record for an application.

        This method sends a request to the appropriate API endpoint to create the disbursement.
        It includes user-specific information such as the user's email and roles.

        Args:
            note_data (ApplicationDisbursementDTO): The data for creating the disbursement.
            email (str): The email of the user creating the disbursement to get the user id to be stored as created_by.

        Returns:
            dict: The response data from the API containing the newly created disbursement.

        Raises:
            PassthroughException: If the API response status is not successful (200 or 204).
        """
        user = self.get_user_by_email(email)

        user_id = user.id


        body_data = {
            "application_uid": disbursement_data.application_uid,
            "policy_uid": disbursement_data.policyUid,
            "endorsement_uid":disbursement_data.endorsementUid,
            "amount": disbursement_data.amount,
            "fees": disbursement_data.fees,
            "pay_to": disbursement_data.pay_to,
            "payment_sent_on": disbursement_data.payment_sent_on.isoformat() if isinstance(disbursement_data.payment_sent_on, datetime) else disbursement_data.payment_sent_on,
            "notes": disbursement_data.notes,
            "user_id": user_id,

        }
        response = self.api.make_request("POST", "/applications/disbursement", body_data)

        if response.status_code in [200, 204]:
            return response.json() 
        else:
            raise PassthroughException(response.status_code, response.text)
        
    async def get_application_disbursement(self, application_uid: str):
        """
        Retrieves the disbursement details for a specific application.

        This method fetches the disbursement details for the given application UID by making
        a GET request to the phoenix API. It enriches the response data with the user names.

        Args:
            application_uid (str): The unique identifier of the application whose disbursements are to be retrieved.

        Returns:
            list: A list of disbursement records associated with the application.

        Raises:
            PassthroughException: If the API response is unsuccessful or if the disbursement retrieval fails.
        """
        response = self.api.make_request("GET", f"/applications/{application_uid}/disbursement")

        if response.status_code == 200:
            data = response.json()
            for disbursement in data:
                user = self.db.query(User).filter(User.id == disbursement["created_by"]).first()
                disbursement["created_by"] = user.name if user else "Unknown User"
            return (data)
        else:
            raise PassthroughException(response.status_code, response.text)
        
    async def update_application_disbursement(
        self,
        disbursement_id: int,
        disbursement_data: ApplicationDisbursementDTO,
        email: str,
    ) -> dict | None:
        """
        Updates an existing application disbursement record via external API.

        This method calls the external API endpoint to update the disbursement identified by
        `disbursement_id`. It includes user-specific information such as the email to retrieve
        the user ID and passes the updated disbursement data.

        Args:
            disbursement_id (int): The ID of the disbursement to update.
            disbursement_data (ApplicationDisbursementDTO): The updated disbursement data.
            email (str): Email of the user performing the update, used to fetch user ID.

        Returns:
            dict | None: The updated disbursement record returned by the API, or None if not found.

        Raises:
            PassthroughException: If the API response status indicates failure.
        """
        user = self.get_user_by_email(email)
        if not user:
            raise PassthroughException(404, "User not found")

        user_id = user.id

        body_data = {
            "application_uid": disbursement_data.application_uid,
            "policy_uid": disbursement_data.policyUid,
            "endorsement_uid": disbursement_data.endorsementUid,
            "amount": disbursement_data.amount,
            "fees": disbursement_data.fees,
            "pay_to": disbursement_data.pay_to,
            "payment_sent_on": disbursement_data.payment_sent_on.isoformat()
                if isinstance(disbursement_data.payment_sent_on, datetime) else disbursement_data.payment_sent_on,
            "notes": disbursement_data.notes,
            "user_id": user_id,
        }

        response = self.api.make_request("PUT", f"/applications/disbursement/{disbursement_id}", body_data)

        if response.status_code in [200, 204]:
            return response.json()
        elif response.status_code == 404:
            return None
        else:
            raise PassthroughException(response.status_code, response.text)


        
    async def delete_application_disbursement(self, disbursement_id: int, email:str):
        """
        Deletes a disbursement record by its ID.

        This method sends a DELETE request to the phoenix API endpoint to delete the disbursement.
        It also includes the user-specific information (email) who is performing the deletion to get user_id.

        Args:
            disbursement_id (int): The ID of the disbursement to be deleted.
            email (str): The email of the user performing the deletion.

        Returns:
            The message is being returned from the api about the success

        Raises:
            PassthroughException: If the API response status is not successful.
        """
        user = self.get_user_by_email(email)
        
        user_id = user.id
        body_data = {"user_id": user_id}

        response = self.api.make_request("DELETE", f"/applications/disbursement/{disbursement_id}", body_data )
        return
    
    async def get_public_file_presigned_url(self, application_uid: str, file_id: int):
            """
            Get a presigned URL for a file by proxying the request to phoenix.
            
            Args:
                request (FilePresignedRequestDTO): DTO containing parameters such as 
                application_uid (str): The unique identifier of the application
                file_id (int): The ID of the file to get presigned URL for
                
            Returns:
                dict: Response containing the presigned URL
                
            Raises:
                PassthroughException: If the request fails or returns non-200 status
            """                
            return self.repository.get_public_file_presigned_url(application_uid, file_id)
    
    def get_application_status(self, application_uid: str, phoenix_db) -> str:
        query = text("""
            SELECT s.status
            FROM applications a
            JOIN application_statuses s ON s.application_id = a.id         
            WHERE a.application_uid = :application_uid
            ORDER BY s.created_at DESC
            LIMIT 1
        """)
        
        result = phoenix_db.execute(query, {"application_uid": application_uid}).fetchone()
        
        if result:
            return result[0]
        else:
            return {"status": None}
        

    async def send_firstlink_email_notification(
        self,
        phoenix_db: Session,
        application_uid: str,
        accepted_quote: AcceptQuoteDTO,
        session_data: SimpleNamespace
    ):
        # dont send the email if the down payment collected
        if accepted_quote.dp_collected:
            return  
        
        # Code to fetch the quote_numer related to the latest qupte accepted
        latest_quote_query = self.db.query(AcceptedQuote.quote_uid) \
            .filter(AcceptedQuote.application_uid == application_uid, AcceptedQuote.deleted_at == None) \
            .order_by(AcceptedQuote.created_at.desc()) \
            .first()
        

        latest_quote_uid = latest_quote_query[0]

        query = text("""
            SELECT q.external_identifiers AS QuoteNumber
            FROM phoenix.quotes q
            WHERE q.quote_uid = :quote_uid
        """)

        result = phoenix_db.execute(query, {"quote_uid": latest_quote_uid}).fetchone()

        quote_number= ""
        if result:
            # Convert the string representation of the dictionary into an actual dictionary
            result_dict = ast.literal_eval(result[0]) if result[0] else {}  # Safely evaluate the string to a dict
            
            quote_number = result_dict.get('QuoteNumber', '')


        application = await self.get_application(application_uid)
        provider_short_name = application["quotes"][0]["providerShortName"]
        if provider_short_name != "FIRSTLink":
            return

        email_queue = EmailQueue()
        broker_email = session_data.email

        insured = application.get("insured", {})
        name = insured.get("name")
        contact = insured.get("contact", {})
        email = contact.get("email")
        agency_uid = application.get("agencyUid")

        agency = self.db.query(Agency).filter_by(agency_uid=agency_uid).first()
        if not agency:
            logger.warning(f"No agency found with UID: {agency_uid}")
            return

        subject = f"{agency.name} Requests Your Approval to Activate Your Loan"
        body = generate_firstlink_email_body(
            quote_number=quote_number,
            insured_name=name,
            agency_name=agency.name,
            agent_email=session_data.email,
            payment_link="https://www.firstecomplete.com/?entity=G04878",
        )

        if email:
            email_queue.send_message(email, subject, body)
        if broker_email:
            email_queue.send_message(broker_email, subject, body)

    async def generate_body(self,application_uid,phoenix_db,accepted_quote,agency,session_data,name,presigned_url,quote_number,payment_link):

        subject = f"{agency.name} Requests Your Approval to Activate Your Loan"

        body = None
        status = self.get_application_status(application_uid,phoenix_db)

        body = generate_firstlink_email_body(
            insured_name=name,
            agency_name=agency.name,
            agent_email=session_data.email,
            payment_link=payment_link,
            finance_agreement_url=presigned_url
        )

        return subject,body    
    
    async def delete_application_endorsement(self, endorsement_uid: str ):
        """
        Delete an endorsement and its associated quotes.

        This service method logs the deletion request and delegates
        the deletion operation to the repository layer.

        Args:
            endorsement_uid (str): The unique identifier of the endorsement to delete.

        Returns:
            The deleted endorsement object returned by the repository.
        """
        logger.info(
            "Service: delete_application_endorsement", 
            extra={"endorsement_uid": endorsement_uid}
        )
        
        return self.repository.delete_application_endorsement(endorsement_uid)

    
    def create_new_application_for_requote(self, application: ApplicationRequestDTO):
        """
        Create a new application for requote.
        This endpoint allows an admin to create a new application for requote.
        It requires the application data and a flag indicating if the provider is Firstlink.
        :param application: The application data for the new application.   
        :param
        firstlink_provider: A boolean flag indicating if the provider is Firstlink.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """
        application_uid = application.uid

        body_data = self.create_application_body_data(application, application_uid)
        body_data["firstlink_provider"] = application.firstlink_provider

        logger.info("Creating new application for requote", extra={"application_uid": application_uid, "body_data": body_data})

        return self.repository.update_application_for_create_new_quote(body_data)


    def create_application_body_data(self, application: ApplicationRequestDTO, application_uid: str = None):
        """
        Generates a structured dictionary representing the body data for an application request,
        suitable for submission to an external API.
        Args:
            application (ApplicationRequestDTO): The application data transfer object containing 
                all relevant information about the insured, policies, and agency.
            application_uid (str, optional): The unique identifier of the application. If provided, 
                it will be included in the generated body data. Defaults to None.
        Returns:
            dict: A dictionary containing the application data in the format required by the API, 
                including:
                - partnerUid: Retrieved from environment variables.
                - agencyUid: UID of the agency submitting the application.
                - type: Type of the application.
                - insured: Details of the insured, including name, addresses, and contact information.
                - policies: A list of policy objects, each including:
                    - carrier and intermediary information
                    - policy number, term, effective and expiration dates
                    - premium, fees (taxStampFee, policyFee, brokerFee)
                    - minimum earned percent, cancellation days
                    - audit and filing information
                    - direct appointment and custom GUID
                - confirmationDate (if provided)
                - isEndorsement (if provided)
        Notes:
            - The function calculates the expiration date for each policy based on the effective date 
            and policy term.
            - Fees for each policy are grouped into taxStampFee, policyFee, and brokerFee.
            - Carrier and intermediary information includes addresses and placement order.
            - Optional fields are only added if they exist in the input DTO.
        """
        body_data = {
            "partnerUid": os.environ.get("PAVO_API_PARTNER"),
            "agencyUid": application.agency_uid,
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

        # Add confirmationDate if present
        if application.confirmation_date:
            body_data["confirmationDate"] = application.confirmation_date.isoformat()

        for policy in application.policies:
            effective_date = datetime.strptime(policy.effective_date, "%Y-%m-%d")
            total_months = effective_date.month + policy.policy_term
            year = effective_date.year + (total_months - 1) // 12
            month = (total_months - 1) % 12 + 1
            expiration_date = effective_date.replace(year=year, month=month)
            policy.expiration_date = expiration_date.strftime("%Y-%m-%d")
            policy_data = {
                "carrier": [],
                "intermediaries": [],
                "policyNumber": policy.policy_number,
                "lobUid": policy.lob_uid,
                "policyTerm": policy.policy_term,
                "effectiveDate": policy.effective_date,
                "expirationDate": policy.expiration_date,
                "premium": policy.premium,
                "fees": [],
                "minimumEarnedPercent": policy.minimum_earned_percent,
                "daysToCancel": policy.days_to_cancel,
                "hasShortRateTerms": policy.has_short_rate_terms,
                "hasFilings": policy.has_filings,
                "directAppointment": policy.direct_appointment,
                "auditablePolicy": policy.auditable_policy,
                "customGuid": policy.custom_guid
            }

            policy_data["fees"] = {
                "taxStampFee": {
                    "amount": policy.fees.taxStampFee
                },
                "policyFee": {
                    "amount": policy.fees.policyFee
                },
                "brokerFee": {
                    "amount": policy.fees.brokerFee
                }
            }

            policy_data["intermediaries"].append(
                {
                    "uid": policy.intermediary_uid,
                    "name": policy.intermediary.name if policy.intermediary else None,
                    "address": (
                        {
                            "address1": policy.intermediary.address.address1,
                            "city": policy.intermediary.address.city,
                            "state": policy.intermediary.address.state,
                            "zip": policy.intermediary.address.zip,
                        }
                        if policy.intermediary
                        else None
                    ),
                    "placement": 1,
                }
            )

            policy_data["carrier"].append(
                {
                    "uid": policy.carrier_uid,
                    "name": policy.carrier.name if policy.carrier else None,
                    "address": (
                        {
                            "address1": policy.carrier.address.address1,
                            "city": policy.carrier.address.city,
                            "state": policy.carrier.address.state,
                            "zip": policy.carrier.address.zip,
                        }
                        if policy.carrier
                        else None
                    ),
                    "placement": 1,
                }
            )
            body_data["policies"].append(policy_data)

        return body_data
    
    def update_application(self, application_uid, application: ApplicationRequestDTO):
        """
        Updates an existing application in the external system.

        Args:
            application_uid (str): The unique identifier of the application to be updated.
            application (ApplicationRequestDTO): The application data transfer object containing 
                updated information for the application, including insured details, policies, and agency.

        Returns:
            Response: The response returned by the repository's `update_application` method 
                after submitting the updated application data.

        Description:
            - Sets the `uid` of the application DTO to the provided `application_uid`.
            - Generates the request body by calling `create_application_body_data`.
            - Adds an "Idempotency-Key" header with a unique UUID to ensure idempotent updates.
            - Calls the repository method `update_application` with the prepared body and headers.
        """
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_SERVICE,
            extra={"application_uid": application_uid}
        )
        application.uid = application_uid

        body_data = self.create_application_body_data(application, application_uid)
        
        extra_headers = {"Idempotency-Key": str(uuid.uuid4())}

        return self.repository.update_application(body_data, extra_headers=extra_headers)



def get_policy_by_lob(policies, lob_uid):
        
        for policy in policies:
            if policy["lobUid"] == lob_uid:
                return policy
        
        return None

def download_file(url, save_path):
    with requests.get(url, stream=True) as r:
        r.raise_for_status()
        with open(save_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)
                
    
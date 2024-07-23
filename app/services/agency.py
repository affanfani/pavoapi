import requests
import os
from datetime import datetime

from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.utils.exceptions import PassthroughException
from app.utils.airtable import AirTable
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack

from app.db.database import SessionLocalPortal
from app.models.referrals import Referral
from app.models.agencies import Agency
from app.models.users import User
from app.models.agency_users import AgencyUser

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class AgencyService:
    
    def __init__(self):
        self = self

    async def signature(self, agency: AgencyDataDTO, agency_uid: str):
        
        signatureUtil = ESignature()
        parameters = await signatureUtil.get_signnow_parameters()
        signatureUtil.configure(parameters)
        token = signatureUtil.create_access_token(parameters)
        print(f"Token: {token}")

        tmp_file_path = await signatureUtil.create_tmp_file(agency_uid)
        
        doc_id = signatureUtil.upload_document(token["access_token"], tmp_file_path)

        try:
            os.remove(tmp_file_path)
        except OSError as e:
            print(f"Error: {e.strerror} - {e.filename}")
        
        signer_role = "Signer"
        doc_payload = self.build_signature_payload(agency, signer_role)
        
        put_doc_response = signatureUtil.update_document(token["access_token"], doc_id['id'], doc_payload)
        document_data = signatureUtil.get_document(token["access_token"], doc_id['id'])
        role_id = document_data['roles'][0]['unique_id']

        embed_invite = signatureUtil.create_embed_invites(token["access_token"], document_data['id'], role_id, agency.agent.email, agency.agent.name)
        
        embed_link = signatureUtil.get_embed_link(token["access_token"], document_data['id'], embed_invite['data'][0]['id'])
        embed_link['data']['document_id'] = document_data['id']

        return embed_link
        
    async def create(self, agency: AgencyDataDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/agency"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        db_url = f"postgresql+psycopg2://{os.environ.get('DB_USER')}:{os.environ.get('DB_PASSWORD')}@{os.environ.get('DB_HOST')}:{os.environ.get('DB_PORT')}/{os.environ.get('DB_NAME')}"
        engine = create_engine(db_url)
        Session = sessionmaker(bind=engine)
        db_session = Session()

        sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email ORDER BY created_at DESC LIMIT 1")
        referral = db_session.execute(sql_text, {"email": agency.agent.email}).fetchone()
        
        if referral:
            referral_code = referral.referral_code
        else:
            referral_code = None

        db_session.commit()
        db_session.close()
        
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
            },
            "referral": referral_code,
        }

        # Make the POST request
        response = requests.post(url, headers=headers, json=body_data)

        if response.status_code == 200:
            data = response.json()

            slack_util = Slack()
            slack_message = f"New Agency Created: {agency.name} - {agency.agent.email}"
            if referral:
                slack_message += f" - Referral: {referral_code}"
            slack_util.send_message(slack_message, "#new-agencies")

            approved = True if agency.eoFileName is not None else False

            agency_data = {
                "agency_uid": data["uid"],
                "name": agency.name,
                "license_number": agency.license,
                "license_state": agency.licenseState,
                "address": agency.address.address1,
                "city": agency.address.city,
                "state": agency.address.state,
                "zip": agency.address.zip,
                "phone": agency.agent.phone,
                "years_in_business": agency.yearsInBusiness,
                "employees": agency.employees,
                "annual_volume": agency.annualVolume,
                "annual_premiums": agency.annualPremium,
                "eo_file": agency.eoFileName,
            }

            # create agency record
            db_session = Session()
            new_agency = Agency(**agency_data)
            db_session.add(new_agency)
            db_session.flush()
            agency_id = new_agency.id
            print(f"Agency ID: {agency_id}")
            db_session.commit()

            user_data = {
                "name": agency.agent.name,
                "email": agency.agent.email,
                "signature_file": agency.signatureFileName,
            }

            # create user record
            db_session = Session()
            new_user = User(**user_data)
            db_session.add(new_user)
            db_session.flush()
            user_id = new_user.id
            print(f"User ID: {user_id}")
            db_session.commit()

            agency_user_data = {
                "agency_id": agency_id,
                "user_id": user_id,
            }
            print(f"Agency User Data: {agency_user_data}")

            # create agency_user record
            db_session = Session()
            new_agency_user = AgencyUser(**agency_user_data)
            db_session.add(new_agency_user)
            db_session.commit()

            
            
            #airTable = AirTable("Agents")
            '''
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
                "Signature": signature["data"]["link"],
                "DocumentID": signature["data"]["document_id"],
                "Referral": referral_code,
                "Approval": approved
            }
            '''
            #airResponse = airTable.create_record(recordData)
            
            return convert_request_to_response(agency, data["uid"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, f"Failed to create agency, PAVO API Response: {response.text}")

    def create_user(self, invites):
        # loop through the invites
        for invite in invites.invites:
            # add each invite to airtable for Agents
            airTable = AirTable("Agents")
            record = airTable.search_record({"UID": invites.agencyUID, "Email": invite.email})
            
            if record is None:
                recordData = {
                    "Email": invite.email, 
                    "Name": invite.name,  
                    "Type": "Member",
                    "UID": invites.agencyUID, 
                    "Approval": True,
                }
                airTable.create_record(recordData)

                email_queue = EmailQueue()
                response = email_queue.send_message(invite.email, "Invited user", invite.name)

    def get_users(self, agency_uid):
        airTable = AirTable("Agents")
        records = airTable.search_records({"UID": agency_uid})

        response = []
        for record in records:
            
            data = {
                "name": record["fields"]["Name"],
                "email": record["fields"]["Email"],
                "isAdmin": True if record["fields"]["Type"] == "Admin" else False,
                "isApproved": True if "Approval" in record["fields"] else False,
            }
            
            response.append(data)
        
        return response
    
    def update_user(self, data = UserUpdateRequestDTO):
        try:
            airTable = AirTable("Agents")
            record = airTable.search_record({"UID": data.agency_uid, "Email": data.user.email})

            uid = record["id"]

            update_data = {}
            if data.user.name is not None:
                update_data["Name"] = data.user.name
            if data.user.is_admin is not None:
                update_data["Type"] = "Admin" if data.user.is_admin else "Member"
            if data.user.is_approved is not None:
                update_data["Approval"] = True if data.user.is_approved else False

            airTable.update_record(uid, update_data)
        
        except Exception as e:
            raise PassthroughException(500, f"Failed to update user, Error: {e}")
    
    def build_signature_payload(self, agency, signer_role="Signer"):
        now = datetime.now()
        client_timestamp = int(now.timestamp())
        
        doc_payload = {
            "texts": [
                {
                    "size": 12,
                    "x": 46,
                    "y": 214,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.agent.name,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 321,
                    "y": 214,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.agent.email,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 46,
                    "y": 283,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.agent.phone,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 321,
                    "y": 283,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.license,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 46,
                    "y": 352,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.name,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 321,
                    "y": 351,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.address.address1,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 46,
                    "y": 420,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.address.city,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 229,
                    "y": 420,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.address.state,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 410,
                    "y": 420,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.address.zip,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 46,
                    "y": 489,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.yearsInBusiness,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 321,
                    "y": 489,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.employees,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 46,
                    "y": 557,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.annualVolume,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 321,
                    "y": 557,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": agency.annualPremium,
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 34,
                    "y": 605,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": "X" if agency.opt == "optIn" else " ",
                    "client_timestamp": client_timestamp
                },
                {
                    "size": 12,
                    "x": 34,
                    "y": 647,
                    "line_height": "9.00",
                    "page_number": 0,
                    "font": "Arial",
                    "data": "X" if agency.opt == "optOut" else " ",
                    "client_timestamp": client_timestamp
                }
            ],
            "fields": [
                {
                    "x": 135,
                    "y": 701,
                    "width": 185,
                    "height": 45,
                    "page_number": 0,
                    "role": signer_role,
                    "required": True,
                    "type": "signature"
                },
                {
                    "x": 355,
                    "y": 733,
                    "width": 156,
                    "height": 13,
                    "page_number": 0,
                    "role": signer_role,
                    "required": False,
                    "type": "text",
                    "label": "Date",
                    "lock_to_sign_date": True,
                    "validator_id": "13435fa6c2a17f83177fcbb5c4a9376ce85befeb",
                }
            ]
        }

        return doc_payload
import requests
import os
from datetime import datetime

from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.utils.exceptions import PassthroughException
from app.utils.airtable import AirTable
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack

from app.db.database import SessionLocal
from sqlalchemy.orm import Session, aliased, contains_eager
from app.models.referrals import Referral
from app.models.agencies import Agency
from app.models.users import User
from app.models.signatures import Signature
from app.models.agency_users import AgencyUser

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class AgencyService:
    
    def __init__(self, db: Session):
        self.db = db
        
    async def create(self, agency: AgencyDataDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/agency"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email ORDER BY created_at DESC LIMIT 1")
        referral = self.db.execute(sql_text, {"email": agency.agent.email}).fetchone()
        
        if referral:
            referral_code = referral.referral_code
        else:
            referral_code = None

        self.db.commit()
        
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
            new_agency = Agency(**agency_data)
            self.db.add(new_agency)
            self.db.flush()
            agency_id = new_agency.id
            print(f"Agency ID: {agency_id}")
            self.db.commit()

            user_data = {
                "name": agency.agent.name,
                "email": agency.agent.email,
                "signature_file": agency.signatureFileName,
            }

            # create user record
            new_user = User(**user_data)
            self.db.add(new_user)
            self.db.flush()
            user_id = new_user.id
            print(f"User ID: {user_id}")
            self.db.commit()

            signature_data = {
                "email": agency.agent.email,
                "signature_file": agency.signatureFileName,
            }

            # create signature record
            new_signature = Signature(**signature_data)
            self.db.add(new_signature)
            self.db.flush()
            self.db.commit()
            
            agency_user_data = {
                "agency_id": agency_id,
                "user_id": user_id,
            }
            print(f"Agency User Data: {agency_user_data}")

            # create agency_user record
            new_agency_user = AgencyUser(**agency_user_data)
            self.db.add(new_agency_user)
            self.db.commit()
            
            airTable = AirTable("Agents")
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
                "Referral": referral_code,
                "Approval": approved
            }
            airResponse = airTable.create_record(recordData)
            
            return convert_request_to_response(agency, data["uid"])
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, f"Failed to create agency, PAVO API Response: {response.text}")

    def create_user(self, invites):
        agency = self.db.query(Agency).filter_by(agency_uid=invites.agencyUID).first()
        print(f"Agency ID: {agency.id}")
        # loop through the invites
        for invite in invites.invites:
            print(f"Invite: {invite}")
            agencyUser = aliased(AgencyUser)
            user = self.db.query(User).join(
                agencyUser, User.id == agencyUser.user_id
            ).options(
                contains_eager(User.agency_users, alias=agencyUser)
            ).filter(
                agencyUser.agency_id == agency.id, User.email == invite.email
            ).first()

            print(f"User: {user}")
            if user is None:
                user_data = {
                    "name": invite.name,
                    "email": invite.email,
                }
                new_user = User(**user_data)
                self.db.add(new_user)
                self.db.flush()
                user_id = new_user.id
                print(f"User ID: {user_id}")
                self.db.commit()

                agency_user_data = {
                    "agency_id": agency.id,
                    "user_id": user_id,
                }
                self.db.add(AgencyUser(**agency_user_data))
                self.db.commit()

                # add each invite to airtable for Agents
                airTable = AirTable("Agents")
                #record = airTable.search_record({"UID": invites.agencyUID, "Email": invite.email})
                
                #if record is None:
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
        print(f"Agency UID: {agency_uid}")
        print("Get Users")
        agency_users = self.db.query(User, AgencyUser, Agency).join(
            AgencyUser, User.id == AgencyUser.user_id
        ).join(
            Agency, Agency.id == AgencyUser.agency_id
        ).filter(
            Agency.agency_uid == agency_uid
        ).all()
                
        print(f"Agency Users: {agency_users}")
        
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
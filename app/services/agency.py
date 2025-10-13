import requests
import os
from datetime import datetime
from fastapi import HTTPException

from app.models.user_roles import UserRole
from app.schemas.agency import AgencyDataDTO, UserUpdateRequestDTO, convert_request_to_response
from app.utils.exceptions import PassthroughException
from app.utils.signatures import ESignature
from app.utils.email import EmailQueue
from app.utils.slack import Slack
from app.utils.pdf_form_filler import PDFFormFiller
from app.utils.aws import generate_presigned_url, get_from_s3, download_from_s3_with_tracking
from app.services.file import FileService
from app.utils.validate_file import validate_file_content
from app.utils.roles import (ADMIN, AGENCY_ADMIN, AGENCY_MEMBER)

from sqlalchemy.orm import Session, aliased, contains_eager
from app.models.referrals import Referral
from app.models.agencies import Agency
from app.models.users import User
from app.models.signatures import Signature
from app.models.agency_users import AgencyUser

from app.templates.invite_user import email_body as invite_user_email_body
from app.templates.new_agency import email_body as new_agency_email_body
from app.templates.send_attachments import generate_email_body
from app.db.queries.agency import GET_AGENCY_USERS

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

class AgencyService:
    
    AGENCY_ADMIN_ROLE = AGENCY_ADMIN
    AGENCY_MEMBER_ROLE = AGENCY_MEMBER
    
    def __init__(self, db: Session):
        self.db = db
        
    async def create(self, agency: AgencyDataDTO):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1/agencies"

        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }

        sql_text = text("SELECT referral_id, email, referral_code FROM portal.referrals WHERE email = :email ORDER BY created_at DESC LIMIT 1")
        referral = self.db.execute(sql_text, {"email": agency.agent.email}).fetchone()
        
        if referral:
            referral_code = referral.referral_code
        else:
            referral_code = None

        approved = False
        eoFile = False if agency.eoFileName is None else await FileService().get_file(agency.eoFileName)

        if eoFile:
            approved = validate_file_content(eoFile.path)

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
            "approved": approved,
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

            agency_data = {
                "agency_uid": data["agencyUid"],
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
                "broker_addon_points": agency.brokerAddOnPoints,
                "finance_broker_fees": agency.financeBrokerFees,
                "eo_file": agency.eoFileName,
                "referral_code": referral_code,
                "approved": approved,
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

            # create user_role record
            user_role_data = {
                "user_id": user_id,
                "role_id": self.AGENCY_ADMIN_ROLE,
            }

            new_user_role = UserRole(**user_role_data)
            self.db.add(new_user_role)
            self.db.commit()

            # create agency_user record
            new_agency_user = AgencyUser(**agency_user_data)
            self.db.add(new_agency_user)
            self.db.commit()
            
            # Pdf form filling starts from here
            input_pdf_url = os.environ.get("UTILITIES_SIGNNOW_AGENCYFILE")
            output_pdf_path = f'/tmp/{data["agencyUid"]}_new_agency.pdf'

            # Needs to be more dynamic TODO 
            pdf_form_inputs = {
                "Text5": agency.name,
                "Text4": agency.license,
                "Text6": agency.address.address1,
                "Text7": agency.address.city,
                "Text8": agency.address.state,
                "Text9": agency.address.zip,
                "Text1": agency.agent.name,
                "Text3": agency.agent.phone,
                "Text2": agency.agent.email,
                "Text10": str(agency.yearsInBusiness),
                "Text11": str(agency.employees),
                "Text12": str(agency.annualVolume),
                "Text13": str(agency.annualPremium),
                "Text14": str(agency.brokerAddOnPoints),
                "Text15": str(agency.financeBrokerFees),
                "Date15_af_date": str(datetime.today().date()),
                "Check Box20": "1",
            }
            image_data = {
                "Text19": agency.signatureFileName
            }
            pdf_filler = PDFFormFiller()
            pdf_filler.process_pdf(input_pdf_url, output_pdf_path, pdf_form_inputs, image_data)
          
            broker_guarantee_form = None
            broker_guarantee_form_capital = None
          
            if agency.financeBrokerFees: 
                today = datetime.today() 
                broker_guarantee_form_url = os.environ.get("UTILITIES_BROKER_GUARANTEE_FORM")
                output_path_broker_guarantee_form = f'/tmp/{data["agencyUid"]}_broker_guarantee_form.pdf'
                pdf_form_inputs = [
                    (0, 59, 195, agency.name),
                    (0, 321, 190, f"{agency.address.address1}"),
                    (0, 321, 210, f"{agency.address.city}, {agency.address.state}"),
                    (0, 270, 510, agency.brokerAddOnPoints[-2]),
                    (0, 350, 621, agency.agent.name),
                    (0, 130, 696, today.strftime("%d/%m/%Y"))
                ]
                image_data = [(agency.signatureFileName, (60, 30), (0, 130, 602))]        
                pdf_filler.process_pdf(broker_guarantee_form_url, output_path_broker_guarantee_form, pdf_form_inputs, image_data)
                
                broker_guarantee_form_url_capital = os.environ.get("UTILITIES_BROKER_GUARANTEE_FORM_CAPITAL")
                output_path_broker_guarantee_form_capital = f'/tmp/{data["agencyUid"]}_broker_guarantee_form_capital.pdf'
                
                pdf_form_inputs = [
                    (0, 80, 420, agency.name),
                    (0, 120, 475, today.strftime("%d/%m/%Y")),
                ]
                
                image_data = [(agency.signatureFileName, (60, 30), (0, 340, 400))]        
                pdf_filler.process_pdf(broker_guarantee_form_url_capital, output_path_broker_guarantee_form_capital, pdf_form_inputs, image_data)
                broker_guarantee_form_capital =  await generate_presigned_url(f"{data["agencyUid"]}_broker_guarantee_form_capital.pdf")
                broker_guarantee_form =  await generate_presigned_url(f"{data["agencyUid"]}_broker_guarantee_form.pdf")
                

            # Sending filled pdf form Email to hello@pavoinsure.com

            email_queue = EmailQueue()
            subject = f"A new agency, {agency.name} has signed up on PAVO!"
            
            eo_file = None
            
            if agency.eoFileName:
                eo_file = await generate_presigned_url(agency.eoFileName)
            sign_up_pdf = await generate_presigned_url(f"{data["agencyUid"]}_new_agency.pdf")
                
            body = generate_email_body(
                    agency_name=agency.name,
                    sign_up_pdf=sign_up_pdf,
                    eo_file=eo_file,
                    broker_guarantee_form=broker_guarantee_form,
                    broker_guarantee_form_capital=broker_guarantee_form_capital
                )
            response = email_queue.send_message("hello@pavoinsure.com", subject, body)


            if approved:
                email_queue = EmailQueue()
                subject = f'"You\'re approved!" Welcome to PAVO \U0001F4A5'
                # preparing email body
                body = new_agency_email_body.format(
                    agent_name=agency.agent.name
                )
                response = email_queue.send_message(agency.agent.email, subject, body)
            
            return convert_request_to_response(agency, data["agencyUid"])
        else:
            print(f"Failed to Create Agency. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    async def generate_signup_pdf(self, agency_uid: str):
        print(f"Generating PDF for Agency UID: {agency_uid}")
        
        agency = self.db.query(Agency).filter(Agency.agency_uid == agency_uid).first()
        if not agency:
            raise HTTPException(status_code=404, detail="Agency not found")
        
        print(f"Agency: {agency.id}")
        
        agency_user = self.db.query(AgencyUser).filter(AgencyUser.agency_id == agency.id).order_by(AgencyUser.created_at.asc()).first()
        if not agency_user:
            raise HTTPException(status_code=404, detail="Agency user not found")
        
        print(f"Agency User: {agency_user.user_id}")
        
        agent = self.db.query(User).filter(User.id == agency_user.user_id).first()
        if not agent:
            raise HTTPException(status_code=404, detail="Agent not found")
        
        print(f"Agent: {agent.email}")
        
        signature = self.db.query(Signature).filter(Signature.email == agent.email).first()
        if not signature:
            raise HTTPException(status_code=404, detail="Signature not found")
        
        print(f"Signature: {signature.signature_file}")
        
        signature_file = signature.signature_file
        if not signature_file:
            raise HTTPException(status_code=404, detail="Signature file not found")
        
        # get signature file from S3 to merge onto pdf
        # Use tracking-aware download to support both organized and legacy S3 paths
        signature_local_path = await download_from_s3_with_tracking(signature_file)

        # Return FileResponse similar to get_from_s3
        from fastapi.responses import FileResponse
        signature_image = FileResponse(signature_local_path, media_type="image/png")
        if signature_image.status_code != 200:
            raise HTTPException(status_code=404, detail="Signature image not found")
        
        input_pdf_url = os.environ.get("UTILITIES_SIGNNOW_AGENCYFILE")
        output_pdf_path = f'/tmp/{agency_uid}_new_agency.pdf'

        print(f"Input PDF URL: {input_pdf_url}")
        print(f"Output PDF Path: {output_pdf_path}")

        # Needs to be more dynamic TODO 
        pdf_form_inputs = {
            "Text5": agency.name,
            "Text4": agency.license_number,
            "Text6": agency.address,
            "Text7": agency.city,
            "Text8": agency.state,
            "Text9": agency.zip,
            "Text1": agent.name,
            "Text3": agency.phone,
            "Text2": agent.email,
            "Text10": str(agency.years_in_business),
            "Text11": str(agency.employees),
            "Text12": str(agency.annual_volume),
            "Text13": str(agency.annual_premiums),
            "Text14": str(agency.broker_addon_points),
            "Text15": str(agency.finance_broker_fees),
            "Date15_af_date": str(datetime.today().date()),
            "Check Box20": "1",
        }
        image_data = {
            "Text19": signature_image
        }

        print(f"PDF Form Inputs: {pdf_form_inputs}")
        print(f"Image Data: {image_data}")

        pdf_filler = PDFFormFiller()
        pdf_filler.process_pdf(input_pdf_url, output_pdf_path, pdf_form_inputs, image_data)
        
        return output_pdf_path
    
    def create_user(self, invites):
        agency = self.db.query(Agency).filter_by(agency_uid=invites.agencyUid).first()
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

                # create user_role record
                user_role_data = {
                    "user_id": user_id,
                    "role_id": self.AGENCY_MEMBER_ROLE,
                }

                new_user_role = UserRole(**user_role_data)
                self.db.add(new_user_role)
                self.db.commit()

                email_queue = EmailQueue()
                subject = f"Welcome! {agency.name} has added you to PAVO!"
                # preparing email body
                body = invite_user_email_body.format(
                    agency_name=agency.name,
                    year=str(datetime.now().year),
                    redirect_link=os.environ.get("PORTAL_URL") + "login",
                )
                response = email_queue.send_message(invite.email, subject, body)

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
        
        response = []
        for agency_user in agency_users:
            user = agency_user[0]
            agency = agency_user[2]

            user_roles = self.db.query(UserRole).filter_by(user_id=user.id).all()
            for role in user_roles:
                if role.role_id == self.AGENCY_ADMIN_ROLE:
                    isAdmin = True
                    break
                else:
                    isAdmin = False

            data = {
                "name": user.name,
                "email": user.email,
                "isAdmin": isAdmin,
                "isApproved": True if agency_user[1].deleted_at is None else False,
            }
            response.append(data)

        return response
    
    def update_user(self, data = UserUpdateRequestDTO):
        try:
            user = self.db.query(User).filter_by(email=data.user.email).first()
            if user is not None:
                agency = self.db.query(Agency).filter_by(agency_uid=data.agency_uid).first()
                if agency is None:
                    raise HTTPException(status_code=404, detail="Agency not found")
                
                # check if user is already assigned to agency
                agency_user = self.db.query(AgencyUser).filter_by(user_id=user.id, agency_id = agency.id).first()

                if data.user.is_approved:
                    if agency_user is None:
                        agency_user_data = {
                            "agency_id": agency.id,
                            "user_id": user.id,
                        }
                        new_agency_user = AgencyUser(**agency_user_data)
                        self.db.add(new_agency_user)
                        self.db.commit()
                    else:
                        # set deleted_at to None
                        agency_user.deleted_at = None
                        self.db.commit()
                else:
                    if agency_user is not None:
                        # set deleted_at to current time
                        agency_user.deleted_at = datetime.now()
                        self.db.commit()

                if data.user.name is not None:
                    user.name = data.user.name
                if data.user.is_admin is not None:
                    role = self.db.query(UserRole).filter_by(user_id=user.id).first()
                    if data.user.is_admin and role.role_id != self.AGENCY_ADMIN_ROLE:
                        role.role_id = self.AGENCY_ADMIN_ROLE
                    elif not data.user.is_admin and role.role_id == self.AGENCY_ADMIN_ROLE:
                        role.role_id = self.AGENCY_MEMBER_ROLE
                        
                self.db.commit()
        
        except Exception as e:
            raise PassthroughException(500, f"Failed to update user, Error: {e}")
        
    async def get_logo_url(self, agency_uid: str):
        agency = self.db.query(Agency).filter(Agency.agency_uid == agency_uid).first()
        if not agency:
            raise HTTPException(status_code=404, detail="Logo not found")
        if not agency.logo_url:
            return {"status": "success", "message": "No logo uploaded", "logo_url": None}


        file_url = await generate_presigned_url(agency.logo_url)
        return file_url

    async def upload_logo(self, agency_uid: int, file_name: str = None):
        agency = self.db.query(Agency).filter(Agency.agency_uid == agency_uid).first()

        if not agency:
            raise HTTPException(status_code=404, detail="Agency not found")

        try:
            file_url = await generate_presigned_url(file_name)

            # Save the logo URL in the database
            agency.logo_url = file_name
            self.db.commit()
        except Exception as e:
            print(f"Error generating presigned URL: {e}")
            raise HTTPException(status_code=500, detail="Failed to generate presigned URL")

        return file_url
    
    async def all_agencies_with_agents(self):
        """
        Retrieves all agencies along with their associated agents.

        This asynchronous method queries the database to fetch information about
        agencies and their agents. It organizes the data into a structured format
        where each agency contains a list of its agents.

        Returns:
            list: A list of dictionaries, where each dictionary represents an agency
            with the following structure:
                - id (int): The ID of the agency.
                - agency_uid (str): The unique identifier of the agency.
                - name (str): The name of the agency.
                - agents (list): A list of dictionaries, each representing an agent
                  with the following keys:
                    - name (str): The name of the agent.
                    - email (str): The email address of the agent.
        """


        result = self.db.execute(
            text(GET_AGENCY_USERS)
        )
        agencies_info = result.mappings().fetchall()

        agencies = {}
        for item in agencies_info:
            uid = item['agency_uid']
            if uid not in agencies:
                agencies[uid] = {
                    "id": item['agency_id'],
                    "agency_uid": uid,
                    "name": item['agency_name'],
                    "agents": []
                }
            agencies[uid]["agents"].append({
                "name": item['agent_name'],
                "email": item['agent_email']
            })

        return list(agencies.values())

    
    def seed_agencies(self):
        # retrieve all agencies from Airtable
        return True
        
        """ airTable = AirTable("Agents")
        records = airTable.get_records()

        for record in records:
            print(f"Record: {record}")
            agency_uid = record["fields"]["UID"]
            agency = self.db.query(Agency).filter_by(agency_uid=agency_uid).first()
            # if the record is for an agency, create the agency
            if record["fields"]["Type"] == "Admin":
                if agency is None:
                    agency_data = {
                        "agency_uid": agency_uid,
                        "license_number": record["fields"]["LicenseNo"],
                        "license_state": record["fields"]["LicenseState"],
                        "name": record["fields"]["Insurance Company"],
                        "address": record["fields"]["Address"],
                        "city": record["fields"]["City"],
                        "state": record["fields"]["State"],
                        "zip": record["fields"]["Zip"][:5],
                        "phone": record["fields"]["Phone"][:16],
                        "years_in_business": record["fields"]["YearsInBusiness"],
                        "employees": record["fields"]["Employees"],
                        "annual_volume": record["fields"]["AnnualVolume"],
                        "annual_premiums": record["fields"]["AnnualPremiums"],
                        "broker_addon_points": record["fields"]["brokerAddOnPoints"],
                        "finance_broker_fees": record["fields"]["financeBrokerFees"],
                        "eo_file": None,
                    }

                    new_agency = Agency(**agency_data)
                    self.db.add(new_agency)
                    self.db.flush()
                    agency_id = new_agency.id
                    print(f"Agency ID: {agency_id}")
                    self.db.commit()
                else:
                    agency_id = agency.id

                role = self.AGENCY_ADMIN_ROLE
            elif record["fields"]["Type"] == "Member":
                if not agency is None:
                    # get the agency id
                    agency_id = agency.id
                else:
                    print("Agency not found")
                    continue

                role = self.AGENCY_MEMBER_ROLE
                
            user_data = {
                "name": record["fields"]["Name"],
                "email": record["fields"]["Email"],
            }

            new_user = User(**user_data)
            self.db.add(new_user)
            self.db.flush()
            user_id = new_user.id
            print(f"User ID: {user_id}")
            self.db.commit()

            agency_user_data = {
                "agency_id": agency_id,
                "user_id": user_id,
            }
            print(f"Agency User Data: {agency_user_data}")

            new_agency_user = AgencyUser(**agency_user_data)
            self.db.add(new_agency_user)
            self.db.commit()

            user_role_data = {
                "user_id": user_id,
                "role_id": role,
            }
            print(f"User Role Data: {user_role_data}")

            new_user_role = UserRole(**user_role_data)
            self.db.add(new_user_role)
            self.db.commit() """



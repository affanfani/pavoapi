from fastapi import HTTPException
from app.models.agencies import Agency
from app.models.users import User
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.user_roles import UserRole
from app.models.agency_users import AgencyUser
from app.utils.aws import generate_presigned_url
from app.utils.roles import ADMIN, AGENCY_MEMBER, AGENCY_ADMIN
from app.schemas.agency import UpdateAgencyDetailsDTO
from app.repository.agencies_repository import AgenciesRepository
from app.utils.pavo_api import PavoAPI
from app.constants import constants
from app.core.log import logger


class AgencyService:
    def __init__(self, db: Session, phoenix_db):
        self.db = db
        self.phoenix_db = phoenix_db
        pavo_api = PavoAPI()
        self.repository = AgenciesRepository(pavo_api=pavo_api, db=self.db)

    # get all the agencies.
    async def get_all_agencies(self):
        # Query the database for all agencies
        agencies_query = (
            self.db.query(Agency)
            .filter(Agency.deleted_at == None)
            .order_by(Agency.created_at.desc())
            .all()
        )
        # Convert query result to list of dictionaries
        agencies = []
        eo_file_exists: bool
        for agency in agencies_query:
            if agency.eo_file is None:
                eo_file_exists = False
            else:
                eo_file_presigned_url = (
                    await generate_presigned_url(agency.eo_file)
                    if agency.eo_file
                    else None
                )
                eo_file_exists = True if eo_file_presigned_url else False
            agencies.append(
                {
                    "id": agency.id,
                    "agency_uid": agency.agency_uid,
                    "name": agency.name,
                    "city": agency.city,
                    "address": agency.address,
                    "state": agency.state,
                    "approved": agency.approved,
                    "hasEOFile": eo_file_exists,
                    "signupDate": agency.created_at,
                }
            )

        return agencies

    # update  agency status
    def update_agency_approval(self, id: int, approved: bool):
        try:
            agency = self.db.query(Agency).filter(Agency.id == id).first()

            if not agency:
                return False

            agency.approved = 1 if approved else 0
            self.db.commit()
            return True

        except Exception as e:
            self.db.rollback()
            raise e

    # agency overview
    async def agency_details(self, agency_id: int):
        # Define the query to get the agency details along with associated users and roles
        query = (
            self.db.query(
                Agency,
                User.id.label("user_id"),
                User.name.label("user_name"),
                User.email.label("user_email"),
                UserRole.role_id.label("user_role"),
                AgencyUser.deleted_at.label("user_status")
            )
            .join(AgencyUser, Agency.id == AgencyUser.agency_id)
            .join(User, AgencyUser.user_id == User.id)
            .outerjoin(UserRole, User.id == UserRole.user_id)
            .filter(
                Agency.id == agency_id, 
                Agency.deleted_at == None,
                User.deleted_at == None,
                UserRole.deleted_at == None
            )
        )

        # Execute the query and return the results
        result = query.all()

        if not result:
            return None

        # Format the result into a single agency object with associated users
        agency_info = result[0][0]
        users = []
        user_role: str
                
        for row in result:
            agency, user_id, user_name, user_email, user_role, user_status = row
            if user_role == ADMIN:
                user_role = "ADMIN"
            elif user_role == AGENCY_ADMIN:
                user_role = "AGENCY_ADMIN"
            elif user_role == AGENCY_MEMBER:
                user_role = "AGENCY_MEMBER"
            users.append(
                {
                    "user_id": user_id,
                    "user_name": user_name,
                    "user_email": user_email,
                    "user_role": user_role,
                    "user_status": "active" if user_status is None else "inactive"
                }
            )

        eo_file_presigned_url = (
            await generate_presigned_url(agency_info.eo_file)
            if agency_info.eo_file
            else None
        )
        signe_up_form = await generate_presigned_url(
            agency_info.agency_uid + "_new_agency.pdf"
        )
        broker_guarantee_form = await generate_presigned_url(
            agency_info.agency_uid + "_broker_guarantee_form.pdf"
        )
        broker_guarantee_form_capital = await generate_presigned_url(
            agency_info.agency_uid + "_broker_guarantee_form_capital.pdf"
        )

        # Provider Info:
        provider_query = """
            SELECT 
                p.provider_uid,
                p.name AS provider_name,
                p.short_name AS provider_short_name,
                p.accepts_new_quotes AS accepts_new_quotes,
                pa.id AS provider_agency_id,
                pa.`reference` AS provider_agency_reference,
                pa.username AS provider_agency_username,
                pa.password AS provider_agency_password,
                pa.finance_broker_fee_approval AS provider_agency_broker,
                CASE 
                    WHEN pa.deleted_at  IS NULL THEN 'Active'
                    ELSE 'Inactive'
                END AS provider_agency_status,
                CASE 
                    WHEN pb.id IS NULL THEN 'Approved' 
                    WHEN pb.deleted_at IS NULL THEN 'Not Approved' 
                    ELSE 'Approved'
                END AS approval_status,
                pb.id AS blacklist_id
            FROM 
                providers p
            LEFT JOIN 
                provider_blacklists pb 
                ON pb.provider_uid = p.provider_uid 
                AND pb.record_uid = :agency_uid
            LEFT JOIN phoenix.provider_agencies pa
                ON pa.provider_uid = p.provider_uid
                AND pa.agency_uid = :agency_uid
            WHERE 
                p.active = 1;
        """

        result = self.phoenix_db.execute(
            text(provider_query), {"agency_uid": agency_info.agency_uid}
        )        
                    
        providers = [
            {
                "provider_agency_id": row["provider_agency_id"],
                "provider_uid": row["provider_uid"],
                "name": row["provider_name"],
                "short_name": row["provider_short_name"],
                "accepts_new_quotes": row["accepts_new_quotes"],
                "reference": row["provider_agency_reference"],
                "username": row["provider_agency_username"],
                "password": row["provider_agency_password"],
                "deleted_at": row["provider_agency_status"],
                "finance_broker_fee_approval": row["provider_agency_broker"],
                "approval_status": row["approval_status"],
                "blacklist_id": row["blacklist_id"],
            }
            for row in result.mappings()
        ]

        # Return the formatted result as per the DTO
        return {
            "id": agency_info.id,
            "agency_uid": agency_info.agency_uid,
            "name": agency_info.name,
            "license_number": agency_info.license_number,
            "license_state": agency_info.license_state,
            "address": agency_info.address,
            "city": agency_info.city,
            "state": agency_info.state,
            "zip": agency_info.zip,
            "phone": agency_info.phone,
            "years_in_business": agency_info.years_in_business,
            "employees": agency_info.employees,
            "annual_volume": agency_info.annual_volume,
            "annual_premiums": agency_info.annual_premiums,
            "eo_file": eo_file_presigned_url,
            "sign_up_form": signe_up_form,
            "broker_guarantee_form": broker_guarantee_form,
            "broker_guarantee_form_capital": broker_guarantee_form_capital,
            "referral_code": agency_info.referral_code,
            "approved": agency_info.approved,
            "created_at": agency_info.created_at,
            "updated_at": agency_info.updated_at,
            "deleted_at": agency_info.deleted_at,
            "users": users,
            "providers": providers,
        }
        
    async def update_agency_details(self, agency_id: int, request: UpdateAgencyDetailsDTO, session_data):
        """
        Updates an existing agency with the provided information.
        Args:
            agency_id (str): The unique identifier of the agency to be updated.
            request (UpdateAgencyDetailsDTO): An object containing the updated agency details.
            session_data: Session-specific data for the current operation (type unspecified).
        Returns:
            The result of the agency modification operation, as returned by the repository.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY_SERVICE,
            extra={
                "agency_id": agency_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
       
        result = self.repository.update_agency_details(agency_id, request)
        
        if not result:
            raise HTTPException(status_code=404, detail="Agency not found")
        
        try:
            clean_data = request.model_dump(exclude_none=True, exclude_unset=True)
            self.repository.update_phoenix_agency(result["agency_uid"], clean_data)
        except Exception as e:
            logger.error(f"Error updating Phoenix: {e}")        
        

from datetime import datetime, timezone
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.schemas.agency import UpdateAgencyDetailsDTO
from app.models.agencies import Agency
from app.constants import constants
from app.core.log import logger

class AgenciesRepository:
    """
    Class to handle the agency repository.
    """
    def __init__(self, pavo_api: PavoAPI, db: Session):
        """
        Initialize the AgenciesRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
        self.api = pavo_api
        self.db = db

    def __handle_request_response(self, response):
        """
        Private class that handle the request response
        """
        if response.status_code == 200:
            data = response.json()
            return data

        else:
            logger.error("Error in PavoAPI call", extra={"status_code": response.status_code, "response_text": response.text})
            raise HTTPException(
                    status_code=response.status_code, detail={"message": "Internal Server Error calling PavoAPi", "status_code": response.status_code}
                )


    def update_agency_details(self, agency_id: int, request: UpdateAgencyDetailsDTO):
        """
        Updates the details of an existing agency based on the provided data.

        Args:
            agency_id (int): The unique identifier of the agency to update.
            request (UpdateAgencyDetailsDTO): An object containing the updated agency fields.
                Only fields explicitly provided (not None or unset) will be updated.

        Returns:
            dict | None: A dictionary with the updated agency information if the agency exists,
            otherwise None.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "agency_id": agency_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        
        query = select(Agency).where(
            Agency.id == agency_id,
            Agency.deleted_at.is_(None)
        )

        result = self.db.execute(query)
        agency = result.scalar_one_or_none()

        if not agency:
            return None
        
        data = request.model_dump(exclude_unset=True, exclude_none=True)
        for key, value in data.items():
            setattr(agency, key, value)
                
        if hasattr(agency, "updated_at"):
            agency.updated_at = datetime.now(timezone.utc)
      
        # Save changes
        self.db.add(agency)
        self.db.commit()
        self.db.refresh(agency)

        # Return the agency updated like dict
        return {
            "agency_uid": agency.agency_uid,
            "name": agency.name,
            "license_number": agency.license_number,
            "license_state": agency.license_state,
            "approved": agency.approved,
            "address": agency.address,
            "city": agency.city,
            "state": agency.state,
            "zip": agency.zip,
            "phone": agency.phone,
            "years_in_business": agency.years_in_business,
            "employees": agency.employees,
            "annual_volume": agency.annual_volume,
            "annual_premium": agency.annual_premiums,
            "referral_code": agency.referral_code
        }
        
    def update_phoenix_agency(self, agency_uid, data: dict):
        """
        Sends an update request to the Phoenix API to modify an existing agency's information.

        Args:
            agency_uid (str): The unique identifier (UID) of the agency to be updated.
            data (dict): A dictionary containing the fields and values to update for the agency.

        Returns:
            dict: The processed response from the Phoenix API after handling it through
            the internal response handler.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "agency_uid": agency_uid,
                "data": data
            }
        )
        response = self.api.make_request("PUT", f"/agencies/admin/{agency_uid}", body_data=data)

        return self.__handle_request_response(response)    
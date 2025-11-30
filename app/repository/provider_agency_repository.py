from sqlalchemy.orm import Session
from fastapi import HTTPException, status
from app.utils.pavo_api import PavoAPI
from app.schemas.provider_agency import ProviderAgencyCreateRequestDTO
from app.core.log import logger
from app.constants import constants


class ProviderAgencyRepository:
    """
    Class to handle the ProviderAgency repository.
    """
    def __init__(self, db: Session, pavo_api: PavoAPI):
        """
        Initialize the ProviderAgencyRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
        self.db = db
        self.api = pavo_api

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

    
    def create_provider_agency(self, request: ProviderAgencyCreateRequestDTO):
        """
        Creates a new provider agency by sending a request to the external API.

        Logs the request details and handles the response, including error handling for conflicts and unexpected issues.

        Args:
            request (ProviderAgencyCreateRequestDTO): The data required to create the provider agency.

        Returns:
            dict: The response from the API, containing the result of the agency creation.

        Raises:
            HTTPException: 
                - If a conflict occurs (HTTP 409) when the provider already exists.
                - If an unexpected error occurs during the API request (HTTP 500).
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_AGENCY,
            extra={
                "payload": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        )
        
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
        
        try:
        
            response = self.api.make_request("POST", f"/provider-agency/admin", body_data=request_dict)
            
            if response.status_code == 409:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=response.json().get("detail", "There is already an assignment for this provider.")
                )
                
            if response.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail="An unexpected error occurred with the PavoAPI service."
                )

            return self.__handle_request_response(response)
        
        except HTTPException as e:            
            logger.error(f"Conflict error: {e.detail}")
            raise e

        except Exception as e:
            logger.error(f"Unexpected error during API call: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred while processing your request."
            )

    def update_provider_agency_by_id(self, id: int, request: dict):
        """
        Updates an existing provider agency by sending an update request to the external API.

        Logs the request details and handles the response.

        Args:
            id (int): The ID of the provider agency to update.
            request (dict): The data required to update the provider agency.

        Returns:
            dict: The response from the API, containing the result of the update operation.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_AGENCY,
            extra={
                "id": id,
                "payload": request
            }
        )
        
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
        
        response = self.api.make_request("PUT", f"/provider-agency/admin/{id}", body_data=request_dict)

        return self.__handle_request_response(response)

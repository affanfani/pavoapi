from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger
from app.constants import constants


class ProviderBlacklistRepository:
    """
    Class to handle the ProviderBlacklist repository.
    """
    def __init__(self, db: Session, pavo_api: PavoAPI):
        """
        Initialize the ProviderBlacklistRepository class.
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

    
    def create_provider_blacklist(self, request: dict):
        """
        Creates a new provider blacklist entry by sending a POST request to the Pavo API.

        Logs the request payload and delegates the request handling to the API.

        Args:
            request (dict): A dictionary containing the data required to create a new provider blacklist entry.

        Returns:
            dict: The response from the Pavo API, typically containing the details of the created blacklist entry.

        Raises:
            HTTPException: If an error occurs while making the API request or if the response indicates failure.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST,
            extra={
                "payload": request
            }
        )
        
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
        
        response = self.api.make_request("POST", f"/provider-blacklist/admin", body_data=request_dict)

        return self.__handle_request_response(response)
    
    
    def update_provider_blacklists_by_id(self, id: int, request: dict ):
        """
        Updates an existing provider blacklist entry by sending a PUT request to the Pavo API.

        Logs the request details and delegates the request handling to the API.

        Args:
            id (int): The unique identifier of the provider blacklist entry to update.
            request (dict): A dictionary containing the updated data for the provider blacklist entry.

        Returns:
            dict: The response from the Pavo API, typically containing the updated blacklist entry details.

        Raises:
            HTTPException: If an error occurs while making the API request or if the response indicates failure.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST,
            extra={
                "id": id,
                "payload": request
            }
        )
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
                
        response = self.api.make_request("PUT", f"/provider-blacklist/admin/{id}", body_data=request_dict)

        return self.__handle_request_response(response)
    
    
    def delete_provider_blacklist_by_provider_uid(self, provider_uid: str, record_uid: str):        
        """
        Deletes a provider blacklist entry by sending a DELETE request to the Pavo API.

        Logs the request details and delegates the request handling to the API.

        Args:
            provider_uid (str): The unique identifier of the provider to be removed from the blacklist.
            record_uid (str): The unique identifier of the record associated with the provider.

        Returns:
            dict: The response from the Pavo API, typically confirming successful deletion.

        Raises:
            HTTPException: If an error occurs while making the API request or if the response indicates failure.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST,
            extra={
                "provider_uid": provider_uid,
                "record_uid": record_uid
            }
        )        
        response = self.api.make_request("DELETE", f"/provider-blacklist/admin/provider_uid/{provider_uid}/record_uid/{record_uid}")

        return self.__handle_request_response(response)

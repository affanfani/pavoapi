import logging
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.utils.pavo_api import PavoAPI

from app.constants import constants


class ApplicationRepository:
    def __init__(self, pavo_api: PavoAPI):
        self.api = pavo_api

    def __handle_response(self, response):
        """
        Handles the HTTP response from the Phoenix service.

        If the response status code is 200, the response body is returned as JSON.
        Otherwise, logs the error and raises an HTTPException with relevant details.

        Args:
            response (httpx.Response): The HTTP response object received from the external API.

        Returns:
            dict: The parsed JSON content of the response if the request was successful.

        Raises:
            HTTPException: If the response has a status code other than 200.
        """
        if response.status_code == 200:
            return response.json()
        else:
            logger.error("Error in Phoenix call", extra={
                "status_code": response.status_code,
                "response_text": response.text
            })
            raise HTTPException(
                status_code=response.status_code,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": response.status_code
                }
            )

    async def get_application_uid(self, application_uid: str):
        """
        Fetches application details from the Phoenix API by application UID.

        This method sends a GET request to the Phoenix service to retrieve the
        application information associated with the specified UID. Handles 
        potential errors by logging them and raising an HTTPException with details.

        Args:
            application_uid (str): The unique identifier of the application.

        Returns:
            Any: Parsed response from the Phoenix API containing the application details.

        Raises:
            HTTPException: If there is an error during the API call or in the response,
                        with status code 500 and additional diagnostic information.

        Logs:
            - API call errors with traceback and full response info when available.
        """
        try:            
            response = self.api.make_request("GET", f"/applications/details/{application_uid}")
#
            return self.__handle_response(response)
        
        except Exception as e:
            logging.error("Error during database operation: %s", e)
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500,
                    "response_text": str(e)
                }
            )
        finally:
            if 'response' in locals():
                logger.error("Error in Phoenix call", extra={
                    "status_code": response.status_code,
                    "response_text": response.text
                })



    def refrest_application_quote(self,quote_uid: str, quote_info: dict):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :param quote_info: The new quote data to be used for refreshing the application.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        :raises ValueError: If the quote_uid or quote_info is invalid.
        """
        url = f"/quotes/refresh_accepted/{quote_uid}"

        response = self.api.make_request("POST", url, quote_info)

        return self.__handle_response(response)
    
    def get_public_file_presigned_url(self, application_uid: str, file_id: int):
        try:          
            url = f"/public-files/applications/{application_uid}/files/{file_id}/presigned-url"
            
            response = self.api.make_request("GET", url)
            
            if response.status_code != 200:
                logger.error("Error in Phoenix call", extra={
                    "status_code": response.status_code,
                    "response_json": response.json() if response.headers.get("Content-Type") == "application/json" else response.text
                })
                
            return self.__handle_response(response)

        except Exception as e:
            logging.error("Error during database operation: %s", e)
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500,
                    "response_text": str(e)
                }
            ) 


    def update_application_for_create_new_quote(self,application: dict):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :param quote_info: The new quote data to be used for refreshing the application.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        :raises ValueError: If the quote_uid or quote_info is invalid.
        """
        url = "/applications/requote"

        response = self.api.make_request("POST", url, application)

        return self.__handle_response(response)

    
    def update_application(self, body_data, extra_headers=None):
        """
        Sends a request to update an application in the external API.

        Args:
            body_data (dict): The request payload containing the application data to be updated.
            extra_headers (dict, optional): Additional HTTP headers to include in the request. 
                Can be used for idempotency keys or custom headers. Defaults to None.

        Returns:
            Any: The processed response returned by the `__handle_response` method. 
                This may include the updated application data or any relevant status information.

        Description:
            - Makes an HTTP PUT request to the "/applications" endpoint using the provided `body_data`.
            - Optionally includes extra HTTP headers in the request if provided.
            - Processes the raw response through the `__handle_response` method before returning it.
        """
        logger.info(
            constants.LOGGER_INFO_GENERATE_NEW_CUOTE,
            extra={"payload": body_data}
        )
        response = self.api.make_request("PUT", "/applications", body_data=body_data, extra_headers=extra_headers)

        return self.__handle_response(response)


    def update_application_for_create_new_quote(self,application: dict):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :param quote_info: The new quote data to be used for refreshing the application.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        :raises ValueError: If the quote_uid or quote_info is invalid.
        """
        url = "/applications/requote"

        response = self.api.make_request("POST", url, application)

        return self.__handle_response(response)
    
    def delete_application_endorsement(self, endorsement_uid: str):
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
            "delete_application_endorsement", 
            extra={"endorsement_uid": endorsement_uid}
        )
        return self.api.make_request("DELETE", f"/applications/endorsement/{endorsement_uid}")  
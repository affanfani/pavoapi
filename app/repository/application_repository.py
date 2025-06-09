import json
import logging
import os
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.utils.pavo_api import PavoAPI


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
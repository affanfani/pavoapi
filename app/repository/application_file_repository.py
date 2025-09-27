import logging
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.utils.pavo_api import PavoAPI
from app.constants import constants


class ApplicationFileRepository:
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

    def update_application_file(self, file_id, requestData):
        payload = requestData.dict(exclude_unset=True)
        
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_FILE,
            extra={
                "file_id": file_id,
                "payload": payload
            }
        )
               
        response = self.api.make_request(
            "PATCH", 
            f"/application-files/{file_id}", 
            body_data=payload
        )
        
        return self.__handle_response(response)
    
    def delete_application_file(self, file_id):
        
        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE,
            extra={"file_id": file_id}
        )
              
        response = self.api.make_request("DELETE", f"/application-files/{file_id}")
        return self.__handle_response(response)
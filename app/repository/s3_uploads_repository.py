from fastapi import HTTPException
from app.core.log import logger
from app.utils.pavo_api import PavoAPI
from app.constants import constants


class S3UploadsRepository:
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

    def get_s3_uploads_by_applicationuid(self, application_uid: str):
        """
        Call the Phoenix API to update the file info in DB

        Args:
            application_uid (str): The Uid of the application.
        """ 
        logger.info(
            "Getting S3 uploads by applicationUid",
            extra={
                "application_uid": application_uid
            }
        )
         
        try:  
            response = self.api.make_request(
                "GET", 
                f"/s3-uploads/{application_uid}"
            )
            logger.info(
                "Response from Phoenix API", 
                extra={
                    "response": response
                }
            )
            
            return self.__handle_response(response)
        
        except Exception as e:
            logger.error(f"Error in request to Phoenix API: {str(e)}")
            raise   
    
import json
import logging
import os
import traceback

import httpx
from fastapi import HTTPException

from app.core.log import logger
from app.schemas.intermediaries import (IntermediaryApprovalRequestDTO)


class IntermediaryRepository:
    def __init__(self):        
        self.api_token = os.getenv("PAVO_API_TOKEN")
        self.api_url = os.getenv("PAVO_API_URL")

    def __handle_response(self, response: httpx.Response):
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

    async def update_intermediary_approval(self, intermediary_uid: str, payload: IntermediaryApprovalRequestDTO):
        """
        Sends an approval update request for a intermediary to the external Phoenix service.

        Converts the approval status from the request payload to an integer and sends a PUT request
        to the external API with authorization headers. Handles and logs errors appropriately.

        Args:
            intermediary_uid (str): Unique identifier of the intermediary whose approval status is to be updated.
            payload (IntermediaryApprovalRequestDTO): Object containing the approval status (`approved` field).

        Returns:
            Any: Parsed response from the Phoenix API, as processed by the `__handle_response` method.

        Raises:
            HTTPException: If an error occurs while making the request to the Phoenix service.
        """        
        url = f"{self.api_url}/api/v1/intermediary/{intermediary_uid}/approval"

        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

        try:
            body = {"approved": int(payload.approved)}
            
            async with httpx.AsyncClient() as client:
                response = await client.put(url, json=body, headers=headers)                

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
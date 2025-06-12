import json
import logging
import os
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.schemas.carriers import (CarrierApprovalRequestDTO, CarrierRequestDTO, CarriersEditRequestDTO)
from app.utils.pavo_api import PavoAPI


class CarriersRepository:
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

    async def update_carrier_approval(self, carrier_uid: str, payload: CarrierApprovalRequestDTO):
        """
        Sends an approval update request for a carrier to the external Phoenix service.

        Converts the approval status from the request payload to an integer and sends a PUT request
        to the external API with authorization headers. Handles and logs errors appropriately.

        Args:
            carrier_uid (str): Unique identifier of the carrier whose approval status is to be updated.
            payload (CarrierApprovalRequestDTO): Object containing the approval status (`approved` field).

        Returns:
            Any: Parsed response from the Phoenix API, as processed by the `__handle_response` method.

        Raises:
            HTTPException: If an error occurs while making the request to the Phoenix service.
        """
        try:
            body = {"approved": int(payload.approved)}
                        
            response = self.api.make_request("PUT", f"/carrier/{carrier_uid}/approval", body_data=body)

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
                
    async def active_inactive_carriers(self, payload: CarriersEditRequestDTO):
        """
        Sends a POST request to the Phoenix service to retrieve active/inactive carrier records.

        This method constructs and sends a POST request with the provided payload to an external service.
        It handles potential errors by logging them and raising an HTTPException with detailed information.
        If the response is unsuccessful (non-200 status code), additional logging is performed in the `finally` block.

        Args:
            payload (CarriersEditRequestDTO): Data Transfer Object containing optional filters such as
                `limit`, `offset`, `name`, and `count`.

        Returns:
            dict: Parsed response from the Phoenix service, typically a list of carriers or a count.

        Raises:
            HTTPException: Raised with a 500 status code if any exception occurs during the request.
        """
        try:
            body = payload
                        
            response = self.api.make_request("POST", f"/carrier/activeinactivecarriers", body_data=body.dict())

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
            if 'response' in locals() and response.status_code != 200:
                logger.error("Error in Phoenix call", extra={
                    "status_code": response.status_code,
                    "response_json": response.json() if response.headers.get("Content-Type") == "application/json" else response.text
                }) 
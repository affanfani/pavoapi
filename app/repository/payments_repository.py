import json
import logging
import os
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.utils.pavo_api import PavoAPI
from app.schemas.application import AdminPaymentIdDTO
from app.services.admin.application import ApplicationService


class PaymentsRepository:
    def __init__(self, db, pavo_api: PavoAPI):
        self.db = db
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

    async def get_payments_uid(self, application_uid: str):
        """
        Retrieves payment information from the Phoenix API for a given application UID.

        Sends a GET request to the Phoenix service at the `/payments/{application_uid}`
        endpoint to fetch the payment details related to the specified application.

        Args:
            application_uid (str): The unique identifier of the application for which 
                                payment details are requested.

        Returns:
            Any: Parsed response from the Phoenix API containing payment information.

        Raises:
            HTTPException: If there is an error during the request or response handling.
                        Returns status code 500 along with diagnostic info.

        Logs:
            - Detailed error logs with stack trace and Phoenix response information
            if available.
        """
        try:
            response = self.api.make_request("GET", f"/payments/{application_uid}")
            
            if response.status_code == 200:
                data = response.json()
                
                payments = data.get("payments")
                if payments is None:
                    logger.warning(f"No payments data for application {application_uid}")
                    data["payments"] = {}
                    
                # Obtener endorsements del backend local
                application_service = ApplicationService(self.db)
                endorsements = application_service.get_endorsements_by_application_id(application_uid)

                return AdminPaymentIdDTO(
                    payment_data=response.json(),
                    endorsements=endorsements
                )
            
            raise HTTPException(
                status_code=response.status_code,
                detail={
                    "message": "Phoenix API call failed",
                    "status_code": response.status_code,
                    "response_text": response.text
                }
            )
        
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
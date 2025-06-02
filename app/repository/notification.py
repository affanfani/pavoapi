import json
import logging
import os
import traceback

from fastapi import HTTPException

from app.core.log import logger
from app.schemas.notification import (SlackNotificationDTO, EmailNotificationDTO)
from app.utils.pavo_api import PavoAPI


class NotificationRepository:
    """
    Service class responsible for sending notifications via Slack and Email.
    """ 
    
    def __init__(self, pavo_api: PavoAPI):
        """
        Inicializa la instancia de NotificationRepository con una dependencia externa.

        Args:
            pavo_api (PavoAPI): Instancia de la clase PavoAPI utilizada para interactuar
                                con el sistema externo o API relacionado con las notificaciones.
        """
        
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

    def send_slack_notification(self, payload: SlackNotificationDTO):
        """
        Sends a Slack notification message based on the entry type and name.

        Args:
            entry_type (str): The type of entry triggering the notification (e.g., 'carrier', 'wholesaler').
            name (str): The name associated with the entry.

        Raises:
            ValueError: If the entry_type is invalid or not recognized.
            InternalException: If the notification could not be sent due to an internal error.
        """
        try:
            body = {
                "entry_type": payload.entry_type,
                "name": payload.name
            }
                        
            response = self.api.make_request("POST", f"/notification/slack", body_data=body)

            return self.__handle_response(response)
        
        except Exception as e:
            logger.error("Error al enviar notificación Slack: %s", str(e))
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500,
                    "response_text": str(e)
                }
            )
            
    def send_email_notification(self, payload: EmailNotificationDTO):
        """
        Sends a Email notification message based on the entry type and name.

        Args:
            entry_type (str): The type of entry triggering the notification (e.g., 'carrier', 'wholesaler').
            name (str): The name associated with the entry.

        Raises:
            ValueError: If the entry_type is invalid or not recognized.
            InternalException: If the notification could not be sent due to an internal error.
        """
        try:
            body = {
                "entry_type": payload.entry_type,
                "name": payload.name
            }
                        
            response = self.api.make_request("POST", f"/notification/email", body_data=body)

            return self.__handle_response(response)
        
        except Exception as e:
            logger.error("Error al enviar notificación Email: %s", str(e))
            traceback.print_exc()
            raise HTTPException(
                status_code=500,
                detail={
                    "message": "Error calling Phoenix",
                    "status_code": getattr(e.response, 'status_code', 500) if hasattr(e, 'response') else 500,
                    "response_text": str(e)
                }
            )
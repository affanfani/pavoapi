import os
import httpx
from fastapi import HTTPException
from app.core.log import logger
from app.schemas.intermediaries import (IntermediaryApprovalRequestDTO)
import logging
import traceback
import json


class IntermediaryRepository:
    def __init__(self):
        self.api_token = os.getenv("PAVO_API_TOKEN")  

    def __handle_response(self, response: httpx.Response):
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
        url = f"http://127.0.0.1:8001/api/v1/intermediary/{intermediary_uid}/approval"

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
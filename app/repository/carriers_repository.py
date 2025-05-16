import os
import httpx
from fastapi import HTTPException
from app.core.log import logger
from app.schemas.carriers import (CarrierApprovalRequestDTO)
import logging
import traceback
import json


class CarriersRepository:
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

    async def update_carrier_approval(self, carrier_uid: str, payload: CarrierApprovalRequestDTO):
        url = f"http://127.0.0.1:8001/api/v1/carrier/{carrier_uid}/approval"

        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }

        try:
            body = {"approved": int(payload.approved)}
            
            async with httpx.AsyncClient() as client:
                response = await client.put(url, json=body, headers=headers)
                #response = await client.put(url, json={"approved": payload.approved}, headers=headers)

            return await self.__handle_response(response)
        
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
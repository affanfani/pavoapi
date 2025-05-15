import os
import httpx
from fastapi import HTTPException
from app.core.log import logger

class CarriersRepository:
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

    async def update_carrier_approval(self, carrier_uid: int, payload: dict):
        url = f"{self.base_url}/api/v1/admin/carrier/{carrier_uid}/approval"
        
        async with httpx.AsyncClient() as client:
            response = await client.put(url, json=payload)

        return await self.__handle_response(response)
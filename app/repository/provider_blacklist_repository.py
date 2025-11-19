from sqlalchemy.orm import Session
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger
from app.constants import constants


class ProviderBlacklistRepository:
    """
    Class to handle the ProviderBlacklist repository.
    """
    def __init__(self, db: Session, pavo_api: PavoAPI):
        """
        Initialize the ProviderBlacklistRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
        self.db = db
        self.api = pavo_api

    def __handle_request_response(self, response):
        """
        Private class that handle the request response
        """
        if response.status_code == 200:
            data = response.json()
            return data

        else:
            logger.error("Error in PavoAPI call", extra={"status_code": response.status_code, "response_text": response.text})
            raise HTTPException(
                    status_code=response.status_code, detail={"message": "Internal Server Error calling PavoAPi", "status_code": response.status_code}
                )

    
    def create_provider_blacklist(self, request: dict):
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST,
            extra={
                "payload": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        )
        
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
        
        response = self.api.make_request("POST", f"/provider-blacklist/admin", body_data=request_dict)

        return self.__handle_request_response(response)
    
    
    def update_provider_blacklists_by_id(self, id: int, request: dict ):
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST,
            extra={
                "id": id,
                "payload": request
            }
        )
        request_dict = request.model_dump(exclude_none=True, exclude_unset=True)
                
        response = self.api.make_request("PUT", f"/provider-blacklist/admin/{id}", body_data=request_dict)

        return self.__handle_request_response(response)
    
    
    def delete_provider_blacklist_by_provider_uid(self, provider_uid: str, record_uid: str):        
        logger.info(
            constants.LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST,
            extra={
                "provider_uid": provider_uid,
                "record_uid": record_uid
            }
        )        
        response = self.api.make_request("DELETE", f"/provider-blacklist/admin/provider_uid/{provider_uid}/record_uid/{record_uid}")

        return self.__handle_request_response(response)

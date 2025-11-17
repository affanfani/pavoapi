from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger


class ProviderAgencyRepository:
    """
    Class to handle the quote repository.
    """
    def __init__(self, pavo_api: PavoAPI):
        """
        Initialize the ProviderAgencyRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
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

    
    def create_provider_agency(self, request: dict):
        
        response = self.api.make_request("POST", f"/provider-agency", body_data=request)

        return self.__handle_request_response(response)


    def update_provider_agency_by_uids(self, provider_uid: str, agency_uid: str, request: dict):
        
        
        response = self.api.make_request("PUT", f"/provider-agency/provider_uid/{provider_uid}/agency_uid/{agency_uid}", body_data=request)

        return self.__handle_request_response(response)

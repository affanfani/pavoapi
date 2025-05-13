from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger

class ApplicationRepository:
    """
    Class to handle the ApplicationRepository.
    """
    def __init__(self, pavo_api: PavoAPI):
        """
        Initialize the ApplicationRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
        self.api = pavo_api

    def __handle_request_response(self, response):
        """
        Private class that handle the request response
        """
        logger.info("PavoAPI response", extra={"response": response})
        if response.status_code == 200:
            data = response.json()
            
            logger.info("PavoAPI call successful", extra={"response": data})
            return data

        else:
            logger.error("Error in PavoAPI call", extra={"status_code": response.status_code, "response_text": response.text})
            raise HTTPException(
                    status_code=response.status_code, detail={"message": "Internal Server Error calling PavoAPi", "status_code": response.status_code}
                )



    def refrest_application_quote(self,quote_uid: str):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the quote_uid.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        """
        url = f"/quotes/refresh_accepted/{quote_uid}/"


        response = self.api.make_request("GET", url)

        return self.__handle_request_response(response)
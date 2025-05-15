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



    def refrest_application_quote(self,quote_uid: str, quote_info: dict):
        """
        Refresh the application quote.
        This endpoint allows an admin to refresh the quote for a specific application.
        It requires the application UID and the new quote data.
        The session data is used to validate the user's roles.
        :param quote_uid: The unique identifier for the quote to be refreshed.
        :param quote_info: The new quote data to be used for refreshing the application.
        :return: The response from the API call.
        :raises HTTPException: If the API call fails or returns an error.
        :raises ValueError: If the quote_uid or quote_info is invalid.
        """
        url = f"/quotes/refresh_accepted/{quote_uid}/"

        response = self.api.make_request("POST", url, quote_info)

        return self.__handle_request_response(response)
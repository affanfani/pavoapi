
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger



class LineOfBusinessRepository:
    """
    Class to handle the policy repository.
    """
    def __init__(self, pavo_api: PavoAPI):
        """
        Initialize the LineOfBusinessRepository class.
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

        
    
    def get_list_lob(self):
        """
        Retrieve a list of lines of business (LOB) by sending an HTTP GET request to the PavoAPI.
        dict: The response from the API containing the list of lines of business.
        """

        url = "/lob"
        
        response = self.api.make_request("GET", url)
    
        return self.__handle_request_response(response)

        


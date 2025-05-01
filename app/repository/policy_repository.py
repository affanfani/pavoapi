
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger



class PolicyRepository:
    """
    Class to handle the policy repository.
    """
    def __init__(self, pavo_api: PavoAPI):
        """
        Initialize the PolicyRepository class.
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

        
    
    def modify_policy(self, policy_uid: str, body: dict):
        """
        Modify a policy by sending an HTTP PATCH request to the PavoAPI API.
        Args:
            policy_uid (str): The unique identifier of the policy to be modified.
            body (dict): A dictionary containing the data to update the policy.
        Returns:
            dict: The response from the API after processing the request.
        Raises:
            Exception: If the API request fails or returns an error response.
        """

        response = self.api.make_request("PATCH", f"/policy/{policy_uid}", body)
    
        return self.__handle_request_response(response)

        


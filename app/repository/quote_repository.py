from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from app.core.log import logger


class QuoteRepository:
    """
    Class to handle the quote repository.
    """
    def __init__(self, pavo_api: PavoAPI):
        """
        Initialize the QuoteRepository class.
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


    def update_quote(self, quote_uid: str, body: dict):
        """
        Modify a quote by sending an HTTP PUT request to the PavoAPI API.
        Args:
            quote_uid (str): The unique identifier of the quote to be modified.
            body (dict): A dictionary containing the data to update the quote.
        Returns:
            dict: The response from the API after processing the request.
        Raises:
            Exception: If the API request fails or returns an error response.
        """
        files = None
        data = body.copy()

        # If the file arrives, we extract it from the JSON body
        upload_file = data.pop("upload_file", None)
        
        if upload_file:
            files = {"upload_file": (upload_file.filename, upload_file.file, upload_file.content_type)}

        response = self.api.make_request("PUT", f"/quotes/admin/{quote_uid}", body_data=data, files=files)

        return self.__handle_request_response(response)

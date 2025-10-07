from fastapi import HTTPException, UploadFile
from app.core.log import logger
from app.utils.pavo_api import PavoAPI
from app.constants import constants


class ApplicationFileRepository:
    def __init__(self, pavo_api: PavoAPI):
        self.api = pavo_api

    def __handle_response(self, response):
        """
        Handles the HTTP response from the Phoenix service.

        If the response status code is 200, the response body is returned as JSON.
        Otherwise, logs the error and raises an HTTPException with relevant details.

        Args:
            response (httpx.Response): The HTTP response object received from the external API.

        Returns:
            dict: The parsed JSON content of the response if the request was successful.

        Raises:
            HTTPException: If the response has a status code other than 200.
        """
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

    def update_replace_file(self, file_id: int, payload_data: dict):
        """
        Call the Phoenix API to update the file info in DB

        Args:
            file_id (int): The ID of the file to replace.
            payload_data (dicta): 
        """ 
        logger.info(
            "Updating application file",
            extra={
                "file_id": file_id, 
                "payload": payload_data
            }
        )
         
        try:  
            response = self.api.make_request(
                "PATCH", 
                f"/application-files/update-file/{file_id}", 
                body_data=payload_data,
            )
            logger.info(
                "Response from Phoenix API", 
                extra={
                    "response": response
                }
            )
            
            return self.__handle_response(response)
        
        except Exception as e:
            logger.error(f"Error in request to Phoenix API: {str(e)}")
            raise
    
    def update_replace_file_pfa(self, name: str, newfile: UploadFile):
        """
        Updates and replaces a PFA (Signed PFA) file through the API.

        This method sends a PUT request to the API endpoint `/application-files/replace-file-pfa`
        to replace an existing PFA file with a new uploaded file. It reads the file content,
        prepares the multipart/form-data payload, and handles the API response.

        Args:
            name (str):
                The name of the existing PFA file to be replaced.
            newfile (UploadFile):
                The new file object to replace the existing PFA file. Should include
                filename, content type, and file content.

        Returns:
            dict or Any:
                The parsed response returned by the API after handling the PUT request.
                Typically includes a success message or status information about the update.
        """
        logger.info(
            constants.LOGGER_INFO_UPDATE_APPLICATION_FILE,
            extra={"name": name}
        )
        
        file_content = newfile.file.read() 
        
        files = {
            "newfile": (newfile.filename, file_content, newfile.content_type)
        }
        data = {"name": name}
          
        response = self.api.make_request(
            "PUT", 
            f"/application-files/replace-file-pfa", 
            data=data,
            files=files
        )
        
        return self.__handle_response(response)
    
    def delete_application_file(self, file_id):
        """
        Sends a DELETE request to remove an application file record from the API.

        This method communicates with the external API to delete a specific 
        application file by its ID. It logs the operation for traceability and 
        delegates the HTTP request to the internal API client.

        Args:
            file_id (int):
                The unique identifier of the application file to be deleted.

        Returns:
            dict or Any:
                The parsed response returned by the API after handling the DELETE request.
                This typically includes a success message or status information.
        """

        logger.info(
            constants.LOGGER_INFO_DELETE_APPLICATION_FILE,
            extra={"file_id": file_id}
        )
              
        response = self.api.make_request("DELETE", f"/application-files/{file_id}")
        return self.__handle_response(response)
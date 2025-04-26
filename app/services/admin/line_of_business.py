from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import PassthroughException


class LineOfBusinessAdminService:
    def __init__(self, db: Session):
        """
        Service class for managing operations related to Lines of Business (LOB).

        This service interacts with the PavoAPI to fetch and manage data related to
        lines of business. It uses a database session for any required database operations.

        Attributes:
            db (Session): The database session used for database operations.
            api (PavoAPI): An instance of the PavoAPI class for making API requests.
        """
        self.db = db
        self.api = PavoAPI()

    async def list(self):
        """
        Fetches a list of lines of business from the PavoAPI.

        This method makes a GET request to the "/lob" endpoint of the PavoAPI.
        If the request is successful, it returns the data as a JSON object.
        If the request fails, it raises a PassthroughException with the status code
        and response text.

        Returns:
            dict: The JSON response containing the list of lines of business.

        Raises:
            PassthroughException: If the API request fails with a non-200 status code.
        """


        url = "/lob"

        response = self.api.make_request("GET", url)
        if response.status_code == 200:
            original_list = response.json()

            data = [
                {'uid': item['lobUid'], 'name': item['lobName'], 'minimumEarnedPercent': item['minimumEarnedPercent']}
                for item in original_list
            ]
            
            return data
        else:
            print(
                f"Failed to get data. Status code: {response.status_code}, Response: {response.text}"
            )
            raise PassthroughException(response.status_code, response.text)

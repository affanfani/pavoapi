from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import PassthroughException

from app.repository.line_of_business_repository import LineOfBusinessRepository

class LineOfBusinessAdminService:
    """
    Service class for managing LOB.
    """
    def __init__(self, repository: LineOfBusinessRepository):
        """
        Initializes the LineOfBusiness service with the given repository.
        Args:
            repository (LineOfBusinessRepository): The repository instance used to interact
                with the line of business data.
        """
        self.repository = repository
    
    def list(self):
        """
        Fetches a list of lines of business from the repository.
        This method retrieves a list of lines of business by calling the repository's
        `get_list_lob` method. The response is processed to extract relevant fields
        and returns a list of dictionaries containing the UID, name, and minimum
        earned percentage for each line of business.
        list[dict]: A list of dictionaries, where each dictionary contains:
            - 'uid' (str): The unique identifier of the line of business.
            - 'name' (str): The name of the line of business.
            - 'minimumEarnedPercent' (float): The minimum earned percentage.
        PassthroughException: If the repository call fails or returns an error.
        """

        response = self.repository.get_list_lob()

        data = [
            {'lobUid': item['lobUid'], 'lobName': item['lobName'], 'minimumEarnedPercent': item['minimumEarnedPercent']}
            for item in response
        ]

        return data
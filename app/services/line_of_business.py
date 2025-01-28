from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import PassthroughException


class LineOfBusinessService:

    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()

    async def list(self):
        url = "/lob"

        # Make the GET request
        response = self.api.make_request("GET", url)
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(
                f"Failed to get data. Status code: {response.status_code}, Response: {response.text}"
            )
            raise PassthroughException(response.status_code, response.text)

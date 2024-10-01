from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import PassthroughException


class IntermediaryService:

    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()

    def list(self, intermediary_uid, name, offset, limit, count):
        url = "/intermediary/list"

        # set the body data
        body_data = {
            "uid": intermediary_uid,
            "name": name,
            "limit": limit,
            "offset": offset,
            "count": count,
        }

        # Make the GET request
        response = self.api.make_request("GETB", url, body_data)
        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(
                f"Failed to get data. Status code: {response.status_code}, Response: {response.text}"
            )
            raise PassthroughException(response.status_code, response.text)

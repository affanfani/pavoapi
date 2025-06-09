from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.utils.exceptions import PassthroughException
from app.repository.carriers_repository import CarriersRepository
from app.schemas.carriers import CarrierRequestDTO


class CarrierService:
    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()
        self.repository = CarriersRepository(self.api)

    def list(self, carrier_uid, name, offset, limit, count):
        url = "/carrier/list"

        # set the body data
        body_data = {
            "uid": carrier_uid,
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

    async def active_inactive_carriers(self, request: CarrierRequestDTO):        
        payload = request
        
        return await self.repository.active_inactive_carriers(payload)
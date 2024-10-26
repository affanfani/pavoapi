from sqlalchemy.orm import Session
# from app.models import AcceptedQuote  
from app.utils.exceptions import PassthroughException

from app.utils.pavo_api import PavoAPI

from app.models.users import User

class LedgerService:
    def __init__(self, agency_uid: str,application_uid=None,db: Session = None):
        self.agency_uid=agency_uid
        self.application_uid =application_uid
        self.api = PavoAPI()
        self.db=db
        
    async def get_ledger_data(self):
        # URL for getting ledgers
        url = f"/ledger/?agency_id={self.agency_uid}&application_uid={self.application_uid}"

        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            data = response.json()
            
            broker_emails = [item['user_email'] for item in data if item.get('user_email')]

            # print(broker_emails)

            broker_names = {}

    # Query the User table for names based on broker emails
            if broker_emails:
                brokers =  self.db.query(User).filter(User.email.in_(broker_emails)).all()
                broker_names = {broker.email: broker.name for broker in brokers}

        # Merge broker names back into the data
            print(broker_names)
            for item in data: 
                if 'user_email' in item:
                    item['broker_name'] = broker_names.get(item['user_email'], 'Unknown')
                   
            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

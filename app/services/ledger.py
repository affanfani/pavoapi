from sqlalchemy import func
from sqlalchemy.orm import Session
# from app.models import AcceptedQuote  
from app.models.agencies import Agency
from app.models.payments import Payment
from app.models.accepted_quotes import AcceptedQuote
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
        url = f"/ledger?agency_id={self.agency_uid}&application_uid={self.application_uid}"

        # Make the GET request
        response = self.api.make_request("GET", url)
        
        if response.status_code == 200:
            data = response.json()
            
            broker_emails = [item['user_email'] for item in data if item.get('user_email')]

            broker_names = {}

            # Query the User table for names based on broker emails
            if broker_emails:
                brokers =  self.db.query(User).filter(User.email.in_(broker_emails)).all()
                broker_names = {broker.email: broker.name for broker in brokers}

            # Merge broker names back into the data
            print(broker_names)

            # get all accepted quotes
            accepted_quotes = self.db.query(AcceptedQuote).all()
        

            # Creating a dictionary for O(1) lookup
            quotes_dict = {quote.application_uid: quote.date_pfa_signed for quote in accepted_quotes}

            # Printing the dictionary
            print(quotes_dict)    

        
            print("------>last",quotes_dict.get("app_2uXpaA1RjWA5LI6MxEprbszKcCp"))




            for item in data: 

                item['date_pfa_signed'] = quotes_dict.get(item['application_id']) 
                item['date_pfa_signed'] = item.get('date_pfa_signed').strftime("%Y-%m-%d %H:%M:%S") if item.get('date_pfa_signed') else None
                item['status'] = 'Approved'
                
                if item.get('endorsement_uid') is None:
                     item['endorsement_uid'] = 'New Business'
                else:
                    item['endorsement_uid'] = 'Endorsement'     

               

                if 'user_email' in item:
                    item['user_name'] = broker_names.get(item['user_email'], 'Unknown')

                print("------->",item)

            
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
        
        agency = self.db.query(Agency).filter(Agency.agency_uid == self.agency_uid).first()

        # get all payment requests
        payments = self.db.query(Payment).filter(Payment.agency_uid == self.agency_uid).all()

        for payment in payments:
            ledger_entry = {
                'application_id': '',
                'agency_name': agency.name,
                'broker_office_address': agency.city + ", " + agency.state,
                'user_email': '',
                'insured_name': payment.insured_name,
                'insured_address': payment.policy_holder_city + ", " + payment.policy_holder_state,
                'policy_number': payment.policy_number,
                'effective_date': payment.policy_effective_date,
                'carrier': payment.carrier_name,
                'pavo_id': payment.payment_uid,
                'premium': payment.payment_amount,
                'total_broker_fee': '',
                'total_tax_fee': '',
                'total': payment.payment_amount,
                'coverage_type': payment.coverage_type,
                'transaction_type': payment.transaction.capitalize(),
                'transaction_id': payment.payment_transaction_id,
                'amount_financed': '',
                'down_payment': '',
                'number_of_payments': '',
                'payment_amount': '',
                'paid_amount': payment.payment_amount,
                'payment_type': payment.payment_type,
                'payment_date': payment.payment_date,
                'pf_down_payment': 0,
                'pf_installment_payment': 0,
                'payment_method': payment.payment_method,
                'pf_company': '',
                'status': payment.status.capitalize(),
            }

            data.append(ledger_entry)
            
        return data
from fastapi import HTTPException
import requests, os

from pyairtable import Api
from pyairtable.formulas import match

class AirTable:
    
    def __init__(self, table_name = None):
        self.table_name = table_name

        self.client = Api(os.environ.get("AIRTABLE_ACCESS_TOKEN"))
        self.table = self.client.table(os.environ.get("AIRTABLE_BASE_ID"), self.table_name)

    def set_table(self, table_name):
        self.table_name = table_name
        self.table = self.client.table(os.environ.get("AIRTABLE_BASE_ID"), self.table_name)

    def create_record(self, data):
        return self.table.create(data)

    def update_record(self, record_id, data):
        return self.table.update(record_id, data)    
    
    def get_record(self, record_id):
        return self.table.get(record_id)
    
    def search_record(self, search_criteria):
        formula = match(search_criteria)
        return self.table.first(formula=formula)
    
    def search_records(self, search_criteria):
        formula = match(search_criteria)
        return self.table.all(formula=formula)
    
    def get_records(self):
        return self.table.all(sort=["Created"])


    
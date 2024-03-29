from fastapi import HTTPException
import requests, os

from pyairtable import Api
from pyairtable.formulas import match

class AirTable:
    
    def __init__(self, api_key, base_id, table_name = None):
        self.api_key = api_key
        self.base_id = base_id
        self.table_name = table_name

        self.client = Api(api_key)
        self.table = self.client.table(self.base_id, self.table_name)

    def set_table(self, table_name):
        self.table_name = table_name
        self.table = self.client.table(self.base_id, self.table_name)

    def create_record(self, data):
        return self.table.create(data)

    def update_record(self, record_id, data):
        return self.table.update(record_id, data)    
    
    def get_record(self, record_id):
        return self.table.get(record_id)
    
    def search_record(self, search_criteria):
        formula = match(search_criteria)
        return self.table.first(formula=formula)
    
    def get_records(self):
        return self.table.get_all()


    
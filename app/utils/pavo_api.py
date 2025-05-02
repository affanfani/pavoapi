import urllib3
from urllib3.util.retry import Retry
from fastapi import HTTPException
import requests
import os

class PavoAPI:
    
    def __init__(self):
        self = self

    def make_request(self, method: str, endpoint: str, body_data: dict = None, ip_address: str = None):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1" + endpoint
        
        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}',
            'X-User-IP': ip_address
        }
        
        if method == "POST":
            response = requests.post(url, headers=headers, json=body_data)
        elif method == "GET":
            response = requests.get(url, headers=headers)
        elif method == "GETB":
            response = requests.get(url, headers=headers, json=body_data)
        elif method == "PUT":
            response = requests.put(url, headers=headers, json=body_data)
        elif method == "PATCH":
            response = requests.patch(url, headers=headers, json=body_data)
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, json=body_data)
        else:
            raise HTTPException(status_code=400, detail="Invalid HTTP method")
        
        return response

import urllib3
from urllib3.util.retry import Retry
from fastapi import HTTPException
import requests
import os

class PavoAPI:
    
    def __init__(self):
        self = self

    def make_request(self, method: str, endpoint: str, body_data: dict = None):
        
        url = os.environ.get("PAVO_API_URL") + "/api/v1" + endpoint
        
        headers = {
            'Authorization': f'Bearer {os.environ.get("PAVO_API_TOKEN")}'
        }
        
        retry_strategy = Retry(
            total=3,  # Maximum number of retries
            backoff_factor=0.5,  # Delay between retries (exponential backoff)
            status_forcelist=[404, 500, 502, 503, 504],  # HTTP status codes to retry
        )
        
        http = urllib3.PoolManager(retries=retry_strategy)
        
        if method == "POST":
            response = http.request(method, url, headers=headers, json=body_data)
        elif method == "GET":
            response = http.request(method, url, headers=headers)
        elif method == "GETB":
            response = http.request(method, url, headers=headers, json=body_data)
        elif method == "PATCH":
            response = http.request(method, url, headers=headers, json=body_data)
        elif method == "DELETE":
            response = http.request(method, url, headers=headers)
        else:
            raise HTTPException(status_code=400, detail="Invalid HTTP method")

        #add status code to response
        response.status_code = response.status
        response.text = response.data.decode('utf-8')
        
        return response

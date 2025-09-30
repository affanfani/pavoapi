import urllib3
from urllib3.util.retry import Retry
from fastapi import HTTPException
import requests
import os
from app.core.log import logger

class PavoAPI:
    
    def __init__(self):
        self.base_url = os.environ.get("PAVO_API_URL", "").rstrip("/")
        self.api_token = os.environ.get("PAVO_API_TOKEN")
        if not self.base_url:
            logger.error("PAVO_API_URL environment variable is not set")
        if not self.api_token:
            logger.error("PAVO_API_TOKEN environment variable is not set")

    def make_request(
        self, 
        method: str, 
        endpoint: str, 
        body_data: dict = None, 
        files: dict = None, 
        ip_address: str = None, 
        extra_headers: dict = None,
        use_auth: bool = True
    ):
        """
        Make a request to the Phoenix API.
        
        Args:
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            endpoint: API endpoint (should start with /)
            body_data: Request body data
            ip_address: Optional IP address for X-User-IP header
            
        Returns:
            requests.Response object
        """
        # Ensure endpoint starts with /
        if not endpoint.startswith("/"):
            endpoint = "/" + endpoint
            
        url = f"{self.base_url}/api/v1{endpoint}"
        
        headers = {}
        
        if use_auth:
            headers['Authorization'] = f'Bearer {self.api_token}'
        if ip_address:    
            headers['X-User-IP'] = ip_address
        if extra_headers:
            headers.update(extra_headers)
            
        logger.info(f"Making {method} request to {url}")
        
        try:
            if files:                
                response = requests.request(method, url, headers=headers, data=body_data, files=files)
                logger.info(f"Response status code: {response.status_code}")
                if response.status_code >= 400:
                    logger.error(f"Error response: {response.text}")
                return response
            
            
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
            
            logger.info(f"Response status code: {response.status_code}")
            if response.status_code >= 400:
                logger.error(f"Error response: {response.text}")
                
            return response
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            raise HTTPException(status_code=500, detail=f"Failed to make request to Phoenix API: {str(e)}")

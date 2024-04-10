import signnow_python_sdk
import requests
import os
from base64 import b64encode

from typing import Any

from . import params

class ESignature:
    def __init__(self):
        self.signnow = signnow_python_sdk
        self.url = "https://api.signnow.com"
    
    async def get_signnow_parameters(self):
        param_names = ["ClientID", "ClientSecret", "Environment", "Username", "Password"]
        parameters = await params.get_parameters(param_names, prefix="utilities/signnow")
        assert set(param_names) == set(
            parameters
        ), "able to retrieve all signnow parameters"
        return parameters
    
    def configure(self, parameters: dict[str, Any]):
        self.client_id = parameters["ClientID"]
        self.client_secret = parameters["ClientSecret"]
        self.username = parameters["Username"]
        self.password = parameters["Password"]
        self.environment = parameters["Environment"]
        self.encode_credentials = b64encode((self.client_id + ':' + self.client_secret).encode('utf-8')).decode('utf-8')
        
        self.signnow.Config(
            client_id=parameters["ClientID"],
            client_secret=parameters["ClientSecret"],
            environment="production",
        )

    def create_access_token(self, parameters: dict[str, Any]):
        response = request = requests.post(self.url + "/oauth2/token", data={
            "username": self.username,
            "password": self.password,
            "grant_type": "password",
            "scope": "*"
        }, headers={
            "Authorization": "Basic " + "MmU5ZjQ1OTA4MmJlMTcxNWQyODJjNzZhMmI5NjA1ZjU6M2M0MmYxMTE5Y2Y2YzRjOTZkNjI5OWY2NjI4YmE2NDk=",
            "Accept": "application/json",
            "Content-Type": "application/x-www-form-urlencoded"
        })

        return response.json()
        
        #return self.signnow.OAuth2.request_token(
        #    parameters["Username"],
        #    parameters["Password"],
        #    "*",
        #)

    async def create_tmp_file(self, agency_uid):
        file_name = agency_uid + "_new_agency.pdf"
        file_url = os.environ.get("UTILITIES_SIGNNOW_AGENCYFILE")
        response = requests.get(file_url)
        tmp_file_path = "/tmp/" + file_name
        with open(tmp_file_path, "wb") as file:
            file.write(response.content)

        return tmp_file_path
    
    def upload_document(self, token, file_path):
        return self.signnow.Document.upload(
            token, 
            file_path
        )
    
    def update_document(self, token, doc_id, doc_payload):
        return self.signnow.Document.update(
            token,
            doc_id,
            doc_payload
        )
    
    def get_document(self, token, doc_id):
        return self.signnow.Document.get(
            token,
            doc_id
        )
    
    def create_embed_invites(self, token, doc_id, role_id, email, name):
        return self.signnow.Document.embedded_invite(
            token,
            doc_id,
            {
                "invites": [
                    {
                        "email": email,
                        "role_id": role_id,
                        "order": 1,
                        "redirect_uri": os.environ.get("PORTAL_URL")+"thankyou",
                        "decline_redirect_uri": os.environ.get("PORTAL_URL")+"declined",
                        "first_name": name,
                        "last_name": " ",
                        "auth_method": "none",
                        "expiration_days": 30,
                        "redirect_target": "self"
                    }
                ]
            }
        )
    
    def get_embed_link(self, token, doc_id, invite_id):
        
        return self.signnow.Document.embedded_invite_link(
            token,
            doc_id,
            invite_id,
            {"auth_method":"none"}
        )
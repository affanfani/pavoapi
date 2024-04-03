import signnow_python_sdk
import os

from typing import Any

from . import params

class ESignature:
    def __init__(self):
        self.signnow = signnow_python_sdk
    
    async def get_signnow_parameters(self):
        param_names = ["ClientID", "ClientSecret", "Environment", "Username", "Password"]
        parameters = await params.get_parameters(param_names, prefix="utilities/signnow")
        assert set(param_names) == set(
            parameters
        ), "able to retrieve all signnow parameters"
        return parameters
    
    def configure(self, parameters: dict[str, Any]):
        self.signnow.Config(
            client_id=parameters["ClientID"],
            client_secret=parameters["ClientSecret"],
            environment="production",
        )

    def create_access_token(self, parameters: dict[str, Any]):
        return self.signnow.OAuth2.request_token(
            parameters["Username"],
            parameters["Password"],
            "*",
        )
    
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
                        "redirect_uri": os.environ.get("PORTAL_URL")+"/thankyou",
                        "decline_redirect_uri": os.environ.get("PORTAL_URL")+"/declined",
                        "first_name": name,
                        "last_name": " ",
                        "auth_method": "none",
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
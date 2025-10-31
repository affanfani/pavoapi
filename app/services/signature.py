from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from fastapi import Request

from app.models.signatures import Signature
from app.models.accepted_quotes import AcceptedQuote

from app.schemas.signature import SignatureRequestDTO

from app.services.application import ApplicationService

from app.utils.exceptions import PassthroughException

class SignatureService:
    
    def __init__(self, db: Session):
        self.db = db

    async def add_signature(self, signature: SignatureRequestDTO, request: Request):
        
        user_ip = request.headers.get("X-User-IP")
        print(f"User IP: {user_ip}")

        meta_data = {"ip-address": user_ip} if user_ip else None
        
        if signature.email is None and signature.application_uid is None:
            raise PassthroughException(detail="Email or Application UID is required")
        
        if signature.email is not None and signature.application_uid is not None:
            raise PassthroughException(detail="Email and Application UID cannot be used together")
        
        if signature.email is not None:
            signature_record = self.db.query(Signature).filter(Signature.email == signature.email).first()
            if signature_record is None:
                signature_data = {
                    "email": signature.email,
                    "signature_file": signature.signature_file_name,
                    "meta_data": meta_data,
                }
                new_signature = Signature(**signature_data)
                self.db.add(new_signature)
                self.db.commit()
            else:
                signature_record.signature_file = signature.signature_file_name
                self.db.commit()
        elif signature.application_uid is not None: 
            signature_record = self.db.query(Signature).filter(Signature.application_uid == signature.application_uid).first()
            if signature_record is None:
                signature_data = {
                    "application_uid": signature.application_uid,
                    "signature_file": signature.signature_file_name,
                    "meta_data": meta_data,
                    "full_name": signature.signerFullName,
                    "job_title": signature.signerJobTitle
                }
                new_signature = Signature(**signature_data)
                self.db.add(new_signature)
                self.db.flush()
                self.db.commit()
                signature_id = new_signature.id
            else:
                signature_record.signature_file = signature.signature_file_name
                signature_id = signature_record.id
                self.db.commit()

            # update accept_quote to add the insured signature
            accept_quote = self.db.query(AcceptedQuote).filter(
                AcceptedQuote.application_uid == signature.application_uid,
                AcceptedQuote.quote_uid == signature.quote_uid,
                AcceptedQuote.insured_signature_id == None,
                AcceptedQuote.deleted_at == None
            ).first()
            accept_quote.insured_signature_id = signature_id
            self.db.commit()
            
            # Trigger merging of the pdf with signatures
            application_service = ApplicationService(self.db)
            await application_service.complete_pfa(signature.application_uid, signature.quote_uid)

            await application_service.process_quote(signature.quote_uid)

            await application_service.update_application_status(signature.application_uid, "pendingApproval")
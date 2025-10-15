import os
from types import SimpleNamespace
from fastapi import APIRouter, UploadFile, Depends, File, Form, HTTPException
from sqlalchemy.orm import Session
from app.services.signed_agreement_file_analysis import SignedAgreementFileAnalysisService

from app.models.signed_agreement_file_analysis import SignedAgreementFileAnalysis
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope, session_scope_phoenix
from app.utils.aws import upload_file


router = APIRouter()


@router.post("/files/upload")
async def upload_file(
    provider: str = Form(...),
    application_uid: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    service = SignedAgreementFileAnalysisService(db)
    try:
        file_uuid = await service.upload_file(application_uid, provider, file)
        
        return {
            "uuid": file_uuid, 
            "message": "File uploaded and queued for analysis"
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    
    
@router.get("/files/status/{uuid}")
def get_file_status(
    uuid: str, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    service = SignedAgreementFileAnalysisService(db)
    status = service.get_status(uuid)
    if not status:
        raise HTTPException(status_code=404, detail="File not found")
    return status


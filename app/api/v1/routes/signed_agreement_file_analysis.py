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
    """
    Uploads a file for the specified application and provider, and queues it for analysis.

    Args:
        provider (str): The name of the provider (e.g., insurance company, service provider).
        application_uid (str): The unique identifier of the application to which the file is linked.
        file (UploadFile): The file to be uploaded for processing and analysis.
        db (Session): The database session used to interact with the database.
        session_data (SimpleNamespace): User session data for authentication and authorization.

    Returns:
        dict: A dictionary containing the `uuid` of the uploaded file and a success message.

    Raises:
        HTTPException: If an error occurs during file upload or processing, a 500 status code is returned with the error message.
    """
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
    """
    Retrieves the status of a file using its unique identifier (UUID).

    Args:
        uuid (str): The unique identifier of the file whose status is being queried.
        db (Session): The database session used to interact with the database.
        session_data (SimpleNamespace): User session data for authentication and authorization.

    Returns:
        dict: The status of the file, containing details about its analysis process.

    Raises:
        HTTPException: If the file with the given UUID is not found, a 404 status code is returned with an error message.
    """
    service = SignedAgreementFileAnalysisService(db)
    status = service.get_status(uuid)
    if not status:
        raise HTTPException(status_code=404, detail="File not found")
    return status


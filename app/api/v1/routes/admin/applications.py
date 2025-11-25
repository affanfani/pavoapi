from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.services.admin.application import ApplicationService
from app.services.application import ApplicationService as PortalApplication
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN
from app.db.database import session_scope_phoenix,session_scope
from app.schemas.application import (
    AdminUpdateApplication,
    AdminUpdateQuoteStatusDTO,
    AdminUpdateApplicationStatus,
    ApplicationFileUpdateRequestDTO,
    PolicyEndorsementDTO,
    ApplicationNoteCreateDTO,
    ApplicationDisbursementDTO
)
from app.schemas.insured import InsuredDTO

router = APIRouter()


@router.get("")
async def get_applications(
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)

    # Call the get_all_application method from the service
    return await applicationService.get_all_application(None, None)

@router.get("/details/{application_uid}")
async def get_application_uid(
    application_uid: str,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Retrieve application details by UID.

    This endpoint is restricted to users with the 'ADMIN' role.
    It returns the application information associated with the given `application_uid`.

    Args:
        application_uid (str): Unique identifier of the application to retrieve.
        db (Session): SQLAlchemy database session injected via dependency.
        session_data (SimpleNamespace): Auth session data, injected by OAuth middleware.

    Raises:
        UnauthorizedException: If the requesting user is not an admin.

    Returns:
        JSON response with application details, as returned by ApplicationService.get_application_uid().
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    service = ApplicationService(db)
    
    return await service.get_application_uid(application_uid)

@router.get("/{application_id}")
async def get_application(
    application_id: int,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)
    return await applicationService.get_application_by_id(application_id)


@router.patch("/status/{application_id}")
async def activate_application(
    application_id: int,
    body_data: AdminUpdateApplication,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)
    return await applicationService.activate_application(
        application_id, body_data.AccountNumber
    )


@router.patch("/{application_id}/quote/status/{quote_uid}")
async def application_quote_status_update(
    application_id: int,
    quote_uid: str,
    quote_status: AdminUpdateQuoteStatusDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)
    return await applicationService.application_quote_status_update(
        application_id, quote_uid, quote_status.status
    )


@router.patch("/status/void/{application_uid}")
async def void_application(
    application_uid: str,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)

    return await applicationService.void_application(application_uid)


@router.patch("/status/update/{application_uid}")
async def update_application_status(
    application_status: AdminUpdateApplicationStatus,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)

    return await applicationService.update_application_status(
        application_status.application_uid, application_status.status
    )

@router.post("/files")
async def upload_file(
    application_id: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    applicationService = ApplicationService(db)

    return await applicationService.upload_file(application_id, file)

@router.patch("/details/{insured_uid}")
async def update_application_details(
    insured_uid: str,
    insured_info: InsuredDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    This endpoint allows an admin to update the details of an insured user's application. 
    The operation requires the user to have the appropriate roles, which are validated 
    through the session data.
    
    insured_uid (str): The unique identifier of the insured user whose application 
        details are to be updated.
    insured_info (InsuredDTO): The data transfer object containing the updated 
        application details.
    db (Session): The database session dependency, used to interact with the database.
    session_data (SimpleNamespace): The session data obtained from the OAuth middleware, 
        used to validate user roles.
    
    dict: A dictionary containing the updated application details.
    
    HTTPException: Raised if the user does not have the required roles or if the 
        update operation fails.
    """

    validate_roles(session_data)
    application_service = ApplicationService(db)
    return application_service.update_insured_details_admin(insured_uid, insured_info)



@router.get("/{application_uid}/files")
async def get_application_files(
    application_uid: str,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Get all files for an application.
    
    Parameters:
    - application_uid: The UID of the application
    
    Returns:
    - A list of files associated with the application
    """
    validate_roles(session_data)
    
    application_service = ApplicationService(db)
    return await application_service.get_application_files(application_uid)


@router.patch("/files/{file_id}")
async def update_file_type(
    file_id: int,
    file_data: ApplicationFileUpdateRequestDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Update the file type of an application file.
    
    Parameters:
    - file_id: The ID of the file to update
    - file_data: The data to update, containing the new file_type
    
    Returns:
    - The updated file information
    """
    validate_roles(session_data)
    
    application_service = ApplicationService(db)
    return await application_service.update_file_type(file_id, file_data.file_type)


@router.post("/{application_id}/endorsement")
async def create_endorsement(
    application_id: int,
    endorsement_data: PolicyEndorsementDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    create endorsements for the application 
    """
    validate_roles(session_data)
    application_service = ApplicationService(db)
    return await application_service.create_endorsement(application_id, endorsement_data)
    
# application_notes related 
@router.post("/notes")
async def post_application_note(
    note_data: ApplicationNoteCreateDTO,  
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = PortalApplication(db)
    new_note = await application_service.create_application_note(note_data,session_data.email,session_data.roles)
    
    return {"new_note": new_note}

@router.get("/{application_uid}/notes")
async def get_application_notes(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = PortalApplication(db)

    notes = await application_service.get_application_notes(application_uid)

    return {"notes": notes}

@router.delete("/notes/{note_id}")
async def delete_application_note(
    note_id: int, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = PortalApplication(db)
    
    await application_service.delete_application_note(note_id, session_data.email,session_data.roles)

    return {"message": "Note deleted successfully"}

# appication_disbursements related
@router.post("/disbursement")
async def post_application_note(
    disbursement_data: ApplicationDisbursementDTO,  
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint for creating a new application disbursement.

    This endpoint accepts the disbursement data and creates a new disbursement record 
    for the given application. It associates the disbursement with the user making 
    the request.

    Args:
        disbursement_data (ApplicationDisbursementDTO): The data for creating the disbursement.

    Returns:
        dict: The newly created disbursement record.

    Raises:
        HTTPException: If the disbursement creation fails or there is some bad request.
    """
    application_service = PortalApplication(db)
    new_note = await application_service.create_application_disbursement(disbursement_data,session_data.email)
    
    return {"new_note": new_note}


@router.get("/{application_uid}/disbursement")
async def get_application_notes(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint for retrieving the disbursement details for a specific application.

    This endpoint fetches the disbursement details for the given application UID. 
    It will return a list of disbursements associated with the application.

    Args:
        application_uid (str): The unique identifier of the application whose disbursement is to be retrieved.

    Returns:
        dict: The disbursement details associated with the application.

    Raises:
        HTTPException: If the application can not be retrieved.
    """
    application_service = PortalApplication(db)

    disbursement = await application_service.get_application_disbursement(application_uid)
    return {"disbursement": disbursement}

@router.put("/disbursement/{disbursement_id}")
async def update_application_disbursement(
    disbursement_id: int,
    disbursement_data: ApplicationDisbursementDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint to update an existing application disbursement.

    This endpoint accepts updated disbursement data and calls the external API to update
    the disbursement record identified by `disbursement_id`. It associates the update with
    the user making the request.

    Args:
        disbursement_id (int): The ID of the disbursement to update.
        disbursement_data (ApplicationDisbursementDTO): The updated disbursement data.
        db (Session): Database session.
        session_data (SimpleNamespace): The authenticated user session data.

    Returns:
        dict: The updated disbursement record returned from the external API.

    Raises:
        HTTPException: If the disbursement update fails or the disbursement is not found.
    """
    application_service = PortalApplication(db)

    updated_disbursement = await application_service.update_application_disbursement(
        disbursement_id, disbursement_data, session_data.email
    )

    if not updated_disbursement:
        raise HTTPException(status_code=404, detail="Disbursement not found")

    return {"updated_disbursement": updated_disbursement}


@router.delete("/disbursement/{disbursement_id}")
async def delete_application_note(
    disbursement_id: int, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint for deleting a specific application disbursement.

    This endpoint soft deletes the disbursement record identified by the provided disbursement ID. 
    It marks the disbursement as deleted and associates it with the user performing the deletion.

    Args:
        disbursement_id (int): The unique identifier of the disbursement to be deleted.

    Returns:
        dict: A message confirming that the disbursement was deleted successfully.

    Raises:
        HTTPException: If the disbursement deletion fails or the user does not have the required permissions.
    """
    application_service = PortalApplication(db)
    
    await application_service.delete_application_disbursement(disbursement_id, session_data.email)

    return {"message": "disbursement deleted successfully"}

def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    

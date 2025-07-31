import os
from types import SimpleNamespace
from typing import Union

from fastapi import APIRouter, Depends, Body, UploadFile, File, Form
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.utils.email import EmailQueue
from app.templates.send_insured_link import email_body
from app.templates.send_attachments import generate_firstlink_email_body
from app.templates.send_insured_link_firstinsure import firstindure_email_body
from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope, session_scope_phoenix

from app.models.agencies import Agency

from app.schemas.insured import InsuredDTO
from app.schemas.application import ApplicationRequestDTO, EndorsementRequestDTO, SendQuotesData, AcceptQuoteDTO, ApplicationFileUpdateRequestDTO,ApplicationNoteCreateDTO,DeleteNoteRequest
from app.services.application import ApplicationService
from app.services.file import FileService
from app.utils.aws import upload_file
from app.utils.exceptions import UnauthorizedException

router = APIRouter()



@router.post("")
async def create_application(
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)
    response = applicationService.create(application, session_data)

    return response


@router.put("/{application_uid}")
async def update_application(
    application_uid: str,
    application: ApplicationRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.update(application_uid, application)


@router.get("/{application_uid}")
async def get_application(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return await applicationService.get_application(application_uid)

@router.post("/{application_uid}/endorsement")
async def create_endorsement(
    application_uid: str,
    endorsement: EndorsementRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService()

    response = applicationService.create_endorsement(application_uid, endorsement, session_data)

    return JSONResponse(
        status_code=200, content=response.json()
    )

@router.post("/{application_uid}/quotes/send")
async def send_quotes(
    application_uid: str,
    data: SendQuotesData = Body(...),
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.send_quotes(application_uid, data.email)


@router.post("/{application_uid}/sendlink")
async def send_link(
    application_uid: str,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = ApplicationService(db)
    email_queue = EmailQueue()

    # Retrieve application details
    application = await application_service.get_application(application_uid)
    if not application:
        return JSONResponse(
            status_code=404, content={"message": "Application not found"}
        )

    # Extract insured details
    insured = application.get("insured", {})
    name = insured.get("name")
    contact = insured.get("contact", {})
    email = contact.get("email")
    agencyUid = application.get("agencyUid")
    
    # set payment link
    payment_url = os.environ.get("PORTAL_URL") + "insured/dashboard/" + application_uid
    payment_link = application.get("paymentUrl", payment_url)

    # Extract the quote uid
    accepted_quote = application.get("quotes", {})[0]

    quote_accepted = application.get("quotes", [])[-1]
    quote_number = quote_accepted.get("quoteId")
    print (quote_number, "the quote_id ")
    
    # Fetching the Agency Name
    if not agencyUid:
        return JSONResponse(status_code=404, content={"message": "Agency not found"})
    agency = db.query(Agency).filter_by(agency_uid=agencyUid).first()
    if not agency:
        return JSONResponse(
            status_code=404, content={"message": "Agency does not exist"}
        )
    
    subject = f"{agency.name} Requests Your Approval to Activate Your Loan"
    # Send email if both name and email are available
    if name and email:
        attachment_path = os.environ.get("LOCAL_FILE_PATH", "/tmp/")+"FinanceAgreement_"+accepted_quote["uid"]+".pdf"
        
        file_service = FileService()
        await file_service.get_file_from_url(accepted_quote["pfa"], attachment_path)
        
        application_service = ApplicationService(db)
        s3_key = application_service.generate_s3_key(accepted_quote["uid"], application_uid=application_uid)
        upload_file(attachment_path, s3_key)
        
        presigned_url = await application_service.get_application_file_url(s3_key)

        # making the body none for now and will get updated
        body = None
        status = application_service.get_application_status(application_uid,phoenix_db)

        if accepted_quote.get("providerShortName") == "FIRSTLink":

            if status in ["activated", "latePayment", "intentToCancel"]:
                # Update the subject and made a new email having the different content
                subject = "Insurance payment reminder"
                body = firstindure_email_body.format(
                    insured_name=name,
                    agency_name=agency.name,
                    agent_email=session_data.email,
                    finance_agreement_url=presigned_url
                )                      
            else:
                # preparing email body with all required variables and the updated pament_link
                payment_link= "https://www.firstecomplete.com/?entity=G04878"  
                body = generate_firstlink_email_body(
                    quote_number=quote_number,
                    insured_name=name,
                    agency_name=agency.name,
                    agent_email=session_data.email,
                    payment_link=payment_link,
                    finance_agreement_url=presigned_url
                )
                
        else:
            # preparing email body with all required variables
            body = generate_firstlink_email_body(
                insured_name=name,
                agency_name=agency.name,
                agent_email=session_data.email,
                payment_link=payment_link,
                finance_agreement_url=presigned_url
            )

        response = email_queue.send_message(email, subject, body)
        return JSONResponse(status_code=200, content={"message": response})
    else:
        return JSONResponse(
            status_code=404,
            content={"message": "Unable to find the Insured User email or name"},
        )


@router.post("/{application_uid}/quote/{quote_uid}/accept")
async def accept_quote(
    application_uid: str,
    quote_uid: str,
    data: AcceptQuoteDTO = Body(...),
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)
    return await applicationService.accept_quote(
        application_uid, quote_uid, data, session_data, phoenix_db
    )


@router.get("")
async def list_applications(
    agency_uid: str,
    offset: int = 0,
    search: str = "",
    status: str = "",
    provider: str = "",
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    applicationService = ApplicationService(db)

    return applicationService.list_applications(
        agency_uid, offset, limit, count, search, status, provider, session_data
    )

@router.get("/{application_uid}/files")
async def get_application_files(
    application_uid: str,
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return application_service.get_application_files(application_uid)

@router.post("/files")
async def submit_file(
    application_uid: str = Form(...),
    file_type: str = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return await application_service.submit_application_file(application_uid, file_type, file)

@router.delete("/files/{file_id}")
async def delete_file(
    file_id: int,
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return application_service.delete_application_file(file_id)


@router.patch("/files/{file_id}")
async def update_file_status(
    file_id: int,
    request: ApplicationFileUpdateRequestDTO,
    db: Session = Depends(session_scope)
):
    application_service = ApplicationService(db)
    return application_service.update_application_file_type(file_id, request.file_type)

# application_notes related 
@router.post("/notes")
async def post_application_note(
    note_data: ApplicationNoteCreateDTO,  
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = ApplicationService(db)
    new_note = await application_service.create_application_note(note_data,session_data.email,session_data.roles)
    
    return {"new_note": new_note}

@router.get("/{application_uid}/notes")
async def get_application_notes(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = ApplicationService(db)

    notes = await application_service.get_application_notes(application_uid)

    return {"notes": notes}

@router.delete("/notes/{note_id}")
async def delete_application_note(
    note_id: int, 
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    application_service = ApplicationService(db)
    
    await application_service.delete_application_note(note_id, session_data.email,session_data.roles)

    return {"message": "Note deleted successfully"}


@router.get("/{application_uid}/disbursement")
async def get_application_notes(
    application_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Endpoint for retrieving the disbursement details for a specific application.

    This endpoint fetches the disbursement details for the provided application UID. 
    It retrieves the relevant disbursements from the database and enriches the response data 
    with additional information about the user who created each disbursement.

    Args:
        application_uid (str): The unique identifier of the application whose disbursement is to be retrieved.

    Returns:
        dict: The disbursement details associated with the application, including any relevant user information.

    Raises:
        HTTPException: If the application or disbursements cannot be retrieved or the application does not exist.
    """
    application_service = ApplicationService(db)

    disbursement = await application_service.get_application_disbursement(application_uid)
    return {"disbursement": disbursement}

@router.patch("/details/{insured_uid}")
async def update_application_details(
    insured_uid: str,
    insured_info: InsuredDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    This endpoint allows updating the application details of a user identified by their unique insured UID. 
    It validates the roles of the session data before proceeding with the update operation.
    
    insured_info (InsuredDTO): The data transfer object containing the updated application details.
    
    dict: A dictionary containing the updated application details.
    """

    application_service = ApplicationService(db)
    return application_service.update_application_details(insured_uid, insured_info)

def validate_roles(session_data: SimpleNamespace):
    """
    Validate the roles of the user in the session data.
    """
    roles = getattr(session_data, "roles", [])
    if AGENCY_ADMIN not in roles and AGENCY_MEMBER not in roles:
        raise UnauthorizedException(detail="Access denied, user must have both agency admin and agency member roles.")
    

@router.get("/{application_uid}/files/{file_id}/presigned-url")
async def get_file_presigned_url(
    application_uid: str,
    file_id: int,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Generate a presigned URL for viewing a specific file.
    This endpoint proxies the request to phoenix to get a presigned URL.
    """
    application_service = ApplicationService(db)
    return await application_service.get_file_presigned_url(application_uid, file_id)

    
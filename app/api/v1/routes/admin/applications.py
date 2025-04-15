from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.services.admin.application import ApplicationService
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN
from app.db.database import session_scope_phoenix
from app.schemas.application import (
    AdminUpdateApplication,
    AdminUpdateQuoteStatusDTO,
    AdminUpdateApplicationStatus,
)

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


@router.patch("/status/void/{application_id}")
async def void_application(
    application_id: int,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    applicationService = ApplicationService(db)

    return await applicationService.void_application(application_id)


@router.patch("/status/update/{application_id}")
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
        application_status.application_id, application_status.status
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

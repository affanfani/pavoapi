from types import SimpleNamespace
import json

from fastapi import APIRouter, Depends, Form, UploadFile, File, Response
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from fastapi import HTTPException

from app.db.database import session_scope
from app.schemas.agency import ApprovalUpdate

from app.schemas.agency import AgencyDataDTO, InviteRequestDTO, UserUpdateRequestDTO
from app.services.agency import AgencyService

router = APIRouter()


@router.post("")
async def create_agency(
    agencyData: AgencyDataDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)

    response = await agencyService.create(agencyData)

    return response


@router.post("/users")
async def create_user(
    invites: InviteRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    agencyService.create_user(invites)

    return Response(status_code=200)


@router.get("/{agency_uid}/users")
async def get_users(
    agency_uid: str,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.get_users(agency_uid)

    return response


@router.patch("/users")
async def patch_user(
    data: UserUpdateRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.update_user(data)

    return response

@router.post("/seed")
async def seed_agencies(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    agencyService = AgencyService(db)
    response = agencyService.seed_agencies()

    return response


@router.get("/admin/agencies")
async def all_agencies(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if 1 not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    agencyService = AgencyService(db)
    response = agencyService.get_all_agencies()

    return response


@router.patch("/admin/agencies/{agency_id}")
async def update_agency_approval(
    agency_id: int,
    update: ApprovalUpdate,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if 1 not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    agency_service = AgencyService(db)

    success = agency_service.update_agency_approval(agency_id, update.approved)
    if not success:
        raise HTTPException(status_code=404, detail="Agency not found")

    return {"status": "success", "approved": update.approved}

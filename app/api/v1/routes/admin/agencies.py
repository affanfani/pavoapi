from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from fastapi import HTTPException

from app.db.database import session_scope, session_scope_phoenix
from app.schemas.agency import ApprovalUpdate

from app.services.admin.agency import AgencyService

router = APIRouter()


@router.get("")
async def all_agencies(
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    agencyService = AgencyService(db, phoenix_db)
    response = await agencyService.get_all_agencies()

    return response


@router.patch("/{agency_id}")
async def update_agency_approval(
    agency_id: int,
    update: ApprovalUpdate,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    agency_service = AgencyService(db, phoenix_db)

    success = agency_service.update_agency_approval(agency_id, update.approved)
    if not success:
        raise HTTPException(status_code=404, detail="Agency not found")

    return {"status": "success", "approved": update.approved}


@router.get("/{agency_id}")
async def agency_details(
    agency_id: int,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    agencyService = AgencyService(db, phoenix_db)
    result = await agencyService.agency_details(agency_id)

    if not result:
        raise HTTPException(status_code=404, detail="Agency not found")

    return {"status": "success", "agency": result}

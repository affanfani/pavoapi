from fastapi import APIRouter
from types import SimpleNamespace

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from fastapi import HTTPException

from app.db.database import session_scope
from app.schemas.agency import ApprovalUpdate

from app.services.agency import AgencyService

router = APIRouter()


@router.get("/agencies")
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


@router.patch("/agencies/{agency_id}")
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
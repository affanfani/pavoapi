from fastapi import APIRouter
from types import SimpleNamespace
from app.utils.roles import ADMIN

from fastapi import Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.utils.exceptions import UnauthorizedException
from fastapi import HTTPException

from app.db.database import session_scope, session_scope_phoenix
from app.schemas.agency import ApprovalUpdate, UpdateAgencyDetailsDTO

from app.services.admin.agency import AgencyService
from app.core.log import logger


router = APIRouter()
#service = AgencyService()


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

@router.put("/details/{agency_id}")
async def update_agency_details(
    agency_id: str,
    request: UpdateAgencyDetailsDTO,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),    
):
    """
    Update an existing agency.
    This endpoint allows updating the details of a agency identified by its unique ID.
    Args:
        agency_id (str): The unique identifier of the agency to be updated.
        request (UpdateAgencyDetailsDTO): The data transfer object containing the updated agency information.
        db (Session): The database session dependency.
        session_data (SimpleNamespace): The session data obtained from the OAuth middleware.
    Returns:
        dict: The updated agency information.
    Raises:
        HTTPException: If the user does not have the required roles or if the agency update fails.
    """    
    try:
        agencyService = AgencyService(db, phoenix_db)  
        result = await agencyService.update_agency_details(agency_id, request, session_data)
        return result
    except Exception as e:
        logger.exception(f"Error updating agency: {e}")
        raise HTTPException(status_code=500, detail=str(e))
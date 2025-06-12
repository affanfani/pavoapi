from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope

from app.services.carrier import CarrierService
from app.schemas.carriers import CarrierRequestDTO, CarriersEditRequestDTO


router = APIRouter()


@router.get("/list")
async def list_carriers(
    carriers_uid: str = "",
    name: str = "",
    offset: int = 0,
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    pass
    carriersService = CarrierService(db)

    return carriersService.list(carriers_uid, name, offset, limit, count)

@router.post("/activeinactivecarriers")
async def active_inactive_carriers(
    request: CarriersEditRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):    
    """
    Retrieves a list of active and inactive insurance carriers.

    This endpoint allows fetching insurance carrier records from the system,
    including both active and inactive entries. It supports optional filters
    such as name, pagination (limit and offset), and a count-only flag.

    Args:
        request (CarrierRequestDTO): Request payload containing filtering parameters such as
            `limit`, `offset`, `name`, and `count`.
        db (Session): SQLAlchemy session dependency for database interaction.
        session_data (SimpleNamespace): Session context injected by OAuth middleware, containing
            user authentication and authorization details.

    Returns:
        JSONResponse: A list of carriers matching the filter criteria, or a count object
        if the `count` flag is set to True.
    """
    carriersService = CarrierService(db)   
        
    return await carriersService.active_inactive_carriers(request)
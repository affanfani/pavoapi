from types import SimpleNamespace

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope

from app.services.carrier import CarrierService
from app.schemas.carriers import CarrierRequestDTO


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
    request: CarrierRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):    
    
    carriersService = CarrierService(db)   
        
    return await carriersService.active_inactive_carriers(request)
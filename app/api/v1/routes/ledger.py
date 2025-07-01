from types import SimpleNamespace

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.services.ledger import LedgerService
from app.db.database import session_scope
from app.core.middleware.oauth import agency_admin_middleware
router = APIRouter()

@router.get("")
async def get_ledger(
     agency_id: str = Query(...),
    application_uid: str = Query(None),  
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(agency_admin_middleware),
):
    ledger_service = LedgerService(agency_id,application_uid,db,session_data) 
    ledger_data = await ledger_service.get_ledger_data()
    
    return ledger_data

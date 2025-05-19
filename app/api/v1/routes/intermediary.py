from types import SimpleNamespace
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope
from app.services.admin.intermediary import IntermediaryServices



router = APIRouter()


@router.get("/list")
async def list_intermediaries(
    intermediary_uid: str = "",
    name: str = "",
    offset: int = 0,
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    intermediaryService = IntermediaryServices(db)

    return intermediaryService.list(intermediary_uid, name, offset, limit, count)

from types import SimpleNamespace
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.middleware.oauth import oauth_middleware
from app.db.database import session_scope

from app.services.intermediary import IntermediaryService
from app.schemas.intermediaries import IntermediaryRequestDTO, IntermediariersEditRequestDTO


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
    intermediaryService = IntermediaryService(db)

    return intermediaryService.list(intermediary_uid, name, offset, limit, count)

@router.post("/activeinactiveintermediaries")
async def active_inactive_intermediaries(
    request: IntermediariersEditRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):    
    """
    Retrieves a list of active and inactive insurance intermediaries.

    This endpoint allows fetching insurance carrier records from the system,
    including both active and inactive entries. It supports optional filters
    such as name, pagination (limit and offset), and a count-only flag.

    Args:
        request (IntermediariersEditRequestDTO): Request payload containing filtering parameters such as
            `limit`, `offset`, `name`, and `count`.
        db (Session): SQLAlchemy session dependency for database interaction.
        session_data (SimpleNamespace): Session context injected by OAuth middleware, containing
            user authentication and authorization details.

    Returns:
        JSONResponse: A list of intermediaries matching the filter criteria, or a count object
        if the `count` flag is set to True.
    """
    intermediariesService = IntermediaryService(db)   
        
    return await intermediariesService.active_inactive_intermediaries(request)

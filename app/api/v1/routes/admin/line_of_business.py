from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.db.database import session_scope
from types import SimpleNamespace


from app.core.middleware.oauth import oauth_middleware


from app.services.admin.line_of_business import LineOfBusinessAdminService
from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN


router = APIRouter()


@router.get("")
async def list_lobs(
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")
    
    lob_service = LineOfBusinessAdminService(db)

    return await lob_service.list()

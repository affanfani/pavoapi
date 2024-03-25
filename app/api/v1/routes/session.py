from types import SimpleNamespace

from fastapi import APIRouter, Depends
from app.core.middleware.oauth import oauth_middleware

from app.schemas.session import SessionResponseDTO
from app.schemas.user import UserResponseDTO
#from app.services.session import SessionService

router = APIRouter()

@router.post("/check")
async def check_session(
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    user = UserResponseDTO(
        email=session_data.email,
    )
    
    return SessionResponseDTO(
        is_approved=False,
        is_admin=False,
        account_exists=False,
        user=user,
    )
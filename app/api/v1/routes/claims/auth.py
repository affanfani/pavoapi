from fastapi import APIRouter, Response

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO
from app.services.claims.auth import ClaimAuthService

router = APIRouter()

@router.post("/login", status_code=200)
async def authenticate(
    login: LoginRequestDTO,
    response: Response
):
    authService = ClaimAuthService()
    authService.admin_login(login)

    return Response(status_code=200)

@router.post("/gettoken")
async def get_session_token(
    token: TokenRequestDTO,
):
    authService = ClaimAuthService()
    
    return authService.gettoken(token)

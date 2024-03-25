from fastapi import APIRouter, Response

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO
from app.services.auth import AuthService

router = APIRouter()

@router.post("/login", status_code=200)
async def authenticate(
    login: LoginRequestDTO,
    response: Response
):
    authService = AuthService()
    authService.login(login)

    return Response(status_code=200)

@router.post("/gettoken")
async def get_session_token(
    token: TokenRequestDTO,
):
    authService = AuthService()
    
    return authService.gettoken(token)
from fastapi import APIRouter, Response

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO
from app.services.auth import AuthService
from app.core.log import logger


router = APIRouter()

@router.post("/login", status_code=200)
async def authenticate(
    login: LoginRequestDTO,
    response: Response
):
    authService = AuthService()
    authService.login(login)
    logger.info("User authenticated successfully magic link", extra={
        "username": login.email
    })

    return Response(status_code=200)

@router.post("/gettoken")
async def get_session_token(
    token: TokenRequestDTO,
    response: Response
):
    authService = AuthService()
    logger.info("User authenticated google", extra={
        "token_sesion": token.tokenType
    })

    logger.info("User authenticated", extra={"token_type": token.tokenType, "response": response})
    
    return authService.gettoken(token,response)
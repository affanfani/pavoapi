from fastapi import APIRouter, Response
from fastapi.responses import JSONResponse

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
    
    #return authService.gettoken(token)
    token_response = authService.gettoken(token)
    response = JSONResponse(
        content={
            "message": "Valid token, session started",
            "session_token": token_response.session_token
        }
    )
    
    response.set_cookie(
        key="pavo_session",
        value=token_response.session_token,
        httponly=True,
        secure=False,
        samesite="lax",
        domain=".pavoinsure.com",
        path="/"
    )
    return response
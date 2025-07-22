from fastapi import APIRouter, Response, HTTPException
from fastapi.responses import JSONResponse

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO
from app.services.auth import AuthService
from stytch.core.response_base import StytchError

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
    
    try:
        token_response = authService.gettoken(token)
    except StytchError as e:
        if e.error_type == "unable_to_auth_magic_link":
            raise HTTPException(status_code=401, detail="The magic link has already been used or has expired.")
        raise HTTPException(status_code=500, detail="Error authenticating with Stytch.")    
        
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
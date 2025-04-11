from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.schemas.auth import LoginRequestDTO, TokenRequestDTO
from app.services.auth import AuthService

from app.db.database import session_scope, session_scope_phoenix

router = APIRouter()

@router.post("/login", status_code=200)
async def authenticate(
    login: LoginRequestDTO,
    response: Response,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix)
):
    authService = AuthService(db, phoenix_db)
    authService.login(login)

    return Response(status_code=200)

@router.post("/login/insured")
async def authenticate(
    login: LoginRequestDTO,
    response: Response,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix)
):
    authService = AuthService(db, phoenix_db)
    result = authService.logininsured(login) 

    if result == True:
        return Response(status_code=200)
    else:
     return Response(status_code=404)

@router.post("/gettoken")
async def get_session_token(
    token: TokenRequestDTO,
):
    authService = AuthService()
    
    return authService.gettoken(token)
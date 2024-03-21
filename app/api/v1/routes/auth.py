from fastapi import APIRouter, Depends

from app.schemas.user import AuthRequestDTO
from app.services.user import UserService

router = APIRouter()

@router.post("/")
async def authenticate(
    user: AuthRequestDTO
):
    userService = UserService(user)
    
    return userService.authenticate()
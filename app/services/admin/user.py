from fastapi import HTTPException
from app.models.agencies import Agency
from app.models.users import User
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.user_roles import UserRole
from app.models.agency_users import AgencyUser
from app.utils.roles import ADMIN, AGENCY_MEMBER, AGENCY_ADMIN
from app.schemas.user import UserCreateRequestDTO
from app.repository.users_repository import UsersRepository
from app.utils.pavo_api import PavoAPI
from app.constants import constants
from app.core.log import logger


class UserService:
    def __init__(self, db: Session, phoenix_db):
        self.db = db
        self.phoenix_db = phoenix_db
        pavo_api = PavoAPI()
        self.repository = UsersRepository(pavo_api=pavo_api, db=self.db)

    
    async def create_user(self, request: UserCreateRequestDTO, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY_SERVICE,
            extra={                
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
       
        try:
            user = self.repository.create_user(request)      
            self.repository.create_agency_user(user.id, request.agency_id)
            
            self.repository.create_user_role(user.id, request.role_id)
            
            return {"message": "User created successfully", "user_id": user.id}
                
        except Exception as e:
            logger.error(f"Error updating Phoenix: {e}")
            raise HTTPException(status_code=500, detail=str(e))     
        
            
    async def update_user_by_id(self, user_id: int, request: UserCreateRequestDTO, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY_SERVICE,
            extra={
                "user_id": user_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
       
        result = self.repository.update_user_by_id(user_id, request)
        
        if not result:
            raise HTTPException(status_code=404, detail="User not found")
        
        return result
        

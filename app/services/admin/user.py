from fastapi import HTTPException
from app.models.agencies import Agency
from app.models.users import User
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.models.user_roles import UserRole
from app.models.agency_users import AgencyUser
from app.utils.aws import generate_presigned_url
from app.utils.roles import ADMIN, AGENCY_MEMBER, AGENCY_ADMIN
from app.schemas.user import UserUpdateRequestDTO
from app.repository.agencies_repository import AgenciesRepository
from app.utils.pavo_api import PavoAPI
from app.constants import constants
from app.core.log import logger


class UserService:
    def __init__(self, db: Session, phoenix_db):
        self.db = db
        self.phoenix_db = phoenix_db
        pavo_api = PavoAPI()
        self.repository = AgenciesRepository(pavo_api=pavo_api, db=self.db)

    
    async def create_user(self, request: UserUpdateRequestDTO, session_data):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY_SERVICE,
            extra={                
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
       
        result = self.repository.create_user(request)                
        
        try:
            response_agency_user = self.repository.create_agency_user(result["user_id"], request.agency_id)
            
            if response_agency_user:
                return self.repository.create_user_role(result["user_id"], request.role_id)
                
        except Exception as e:
            logger.error(f"Error updating Phoenix: {e}")        
        
            
    async def update_user_by_id(self, user_id: int, request: UserUpdateRequestDTO, session_data):
        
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
        

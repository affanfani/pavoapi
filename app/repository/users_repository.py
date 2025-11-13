from datetime import datetime, timezone
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.schemas.user import UserCreateRequestDTO
from app.models.users import User
from app.models.user_roles import UserRole
from app.models.agency_users import AgencyUser
from app.constants import constants
from app.core.log import logger

class UsersRepository:
    """
    Class to handle the user repository.
    """
    def __init__(self, pavo_api: PavoAPI, db: Session):
        """
        Initialize the UsersRepository class.
        :param pavo_api: Instance of PavoAPI class
        """
        self.api = pavo_api
        self.db = db

    def __handle_request_response(self, response):
        """
        Private class that handle the request response
        """
        if response.status_code == 200:
            data = response.json()
            return data

        else:
            logger.error("Error in PavoAPI call", extra={"status_code": response.status_code, "response_text": response.text})
            raise HTTPException(
                    status_code=response.status_code, detail={"message": "Internal Server Error calling PavoAPi", "status_code": response.status_code}
                )
            
    def create_user(self, request):
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        
        user = User(
            name = request.name,
            email = request.email,
            deleted_at = request.deleted_at,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        
        logger.info(f"Created user {user.id}")
        
        return user
        
    def create_agency_user(self, user_id: int,  agency_id: int):
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "user_id": user_id,
                "agency_id": agency_id
            }
        ) 
        
        agency_user = AgencyUser(
            agency_id = agency_id,
            user_id = user_id,
            updated_at = datetime.now(timezone.utc),
        )
        self.db.add(agency_user)
        self.db.commit()
        self.db.refresh(agency_user)
        
        logger.info(f"Linked user {user_id} to agency {agency_id}")
        
        return agency_user
        
    def create_user_role(self, user_id, role_id):
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "user_id": user_id,
                "role_id": role_id
            }
        )
        
        user_role = UserRole(
            user_id = user_id,
            role_id = role_id,    
        )
        self.db.add(user_role)
        self.db.commit()
        self.db.refresh(user_role)
        
        logger.info(f"Linked user {user_id} to role {user_role}")
        
        return user_role

    def update_user_by_id(self, user_id: int, request: UserCreateRequestDTO):
        
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_AGENCY,
            extra={
                "user_id": user_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        
        query = select(User).where(
            User.id == user_id,
        )

        result = self.db.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            return None
        
        data = request.model_dump(exclude_unset=True, exclude_none=True)
        for key, value in data.items():
            setattr(user, key, value)
                
        if hasattr(user, "updated_at"):
            user.updated_at = datetime.now(timezone.utc)
      
        # Save changes
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)

        # Return the user updated like dict
        data_user = {
            "agency_id": request.agency_id,
            "name": user.name,
            "email": user.email,
            "deleted_at": user.deleted_at,
        }
                
        if data_user:
            # Update user_role
            return {
                "user_id": request.agency_id,
                #"role_id": user_role.role_id
            }
       
    
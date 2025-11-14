from fastapi import HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.schemas.user import UserCreateRequestDTO, UserUpdateRequestDTO
from app.repository.users_repository import UsersRepository
from app.utils.pavo_api import PavoAPI
from app.constants import constants
from app.core.log import logger


class UserService:
    def __init__(self, db: Session):
        self.db = db
        pavo_api = PavoAPI()
        self.repository = UsersRepository(pavo_api=pavo_api, db=self.db)

    
    async def create_user(self, request: UserCreateRequestDTO, session_data):
        """
        Create a new user in the system.

        Args:
            request (UserCreateRequestDTO): DTO containing the necessary fields
                to create a new user.
            session_data: Metadata or authentication/session context associated
                with the request.

        Returns:
            dict: A response containing a success message and the ID of the newly
                created user.

        Raises:
            HTTPException: If an unexpected error occurs during user creation.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_USER_SERVICE,
            extra={                
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
       
        try:
            user = self.repository.create_user_full(request)
            
            return {"message": constants.MESSAGE_CREATE_USER, "user_id": user.id}
                
        except Exception as e:
            logger.error(f"Error updating Portal: {e}")
            raise HTTPException(status_code=500, detail=str(e))
        
            
    async def update_user_by_id(self, user_id: int, request: UserUpdateRequestDTO, session_data):
        """
        Update an existing user by ID.

        Args:
            user_id (int): Unique identifier of the user to update.
            request (UserUpdateRequestDTO): DTO containing the fields allowed for update.
            session_data: Metadata or authentication/session context associated with the request.

        Returns:
            dict: A structured response containing a success message and the updated user details.
                Includes ID, name, email, role, agency, deleted_at, and updated_at timestamps.

        Raises:
            HTTPException: If any unexpected error occurs during the update process.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_USER_SERVICE,
            extra={
                "user_id": user_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 

        try:
            updated_user = self.repository.update_user_full(user_id, request)
            user = updated_user["user"]
            user_role = updated_user["user_role"]
            agency_user = updated_user["agency_user"]
                                    
            return {
                "message": constants.MESSAGE_UPDATE_USER, 
                "user": {
                    "id": user.id,
                    "name": user.name,
                    "email": user.email,
                    "role_id": user_role.role_id if user_role else None,
                    "agency_id": agency_user.agency_id if agency_user else None,
                    "deleted_at": user.deleted_at,
                    "updated_at": user.updated_at 
                }
            }
            
        except Exception as e:
            logger.error(f"Error updating Portal: {e}")
            raise HTTPException(status_code=500, detail=str(e)) 
        
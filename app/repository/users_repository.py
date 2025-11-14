from datetime import datetime, timezone
from fastapi import HTTPException
from app.utils.pavo_api import PavoAPI
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.schemas.user import UserCreateRequestDTO, UserUpdateRequestDTO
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

    
    def create_user_full (self, request: UserCreateRequestDTO):
        """
        Create a new user along with its associated agency and role records.

        This method handles the full creation workflow:
        - Inserts the main User record.
        - Associates the user with an agency via AgencyUser.
        - Assigns a role to the user via UserRole.
        - Commits all changes as a single transaction.

        Args:
            request (UserCreateRequestDTO): DTO containing all necessary fields 
                to create the user and its relations.

        Returns:
            User: The newly created User instance after being persisted 
                and refreshed from the database.

        Raises:
            HTTPException: If any error occurs during the transaction, 
                returning a 500 status code and rolling back all changes.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_CREATE_USER,
            extra={
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        try:
        
            user = User(
                name=request.name,
                email=request.email,
                deleted_at=request.deleted_at,
            )
            self.db.add(user)
            self.db.flush() 

            
            agency_user = AgencyUser(
                agency_id=int(request.agency_id),
                user_id=user.id
            )
            self.db.add(agency_user)

            
            user_role = UserRole(
                user_id=user.id,
                role_id=int(request.role_id)
            )
            self.db.add(user_role)        
            self.db.commit()        
            self.db.refresh(user)

            return user
        
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Error creating user: {e}")
        
    
    def update_user_full(self, user_id: int, request: UserUpdateRequestDTO):
        """
        Update a user's core information along with its associated 
        agency mapping and role assignment.

        This method performs a full update workflow:
        - Updates the User entity (name, email, deleted_at).
        - Validates and updates the AgencyUser relationship.
        - Validates and updates the UserRole record.
        - Commits all changes as a single transaction.

        Args:
            user_id (int): ID of the user to update.
            request (UserUpdateRequestDTO): DTO containing the fields allowed for update.

        Returns:
            dict: A dictionary containing the updated user, role, and agency mapping.

        Raises:
            HTTPException: If the user, agency association, or role mapping is not found,
                        or if any unexpected error occurs during the update.
        """
        logger.info(
            constants.LOGGER_INFO_ADMIN_UPDATE_USER,
            extra={
                "user_id": user_id,
                "request": request.model_dump(exclude_none=True, exclude_unset=True)
            }
        ) 
        
        user = (
            self.db.query(User)
            .filter(User.id == user_id)
            .first()
        )

        if not user:
            raise Exception("User not found")
        
        user.name = request.name
        user.email = request.email
        user.deleted_at = None if not request.deleted_at else datetime.now(timezone.utc)        
        self.db.flush()
                  
        agency_user = (
            self.db.query(AgencyUser)
            .filter(
                AgencyUser.user_id == user_id,
                AgencyUser.agency_id == int(request.agency_id)
            )
            .first()
        )
        
        if agency_user:
            if request.deleted_at:
                agency_user.deleted_at = datetime.now(timezone.utc)
            else:
                agency_user.deleted_at = None

        if not agency_user:
            raise HTTPException(status_code=404, detail="AgencyUser mapping not found")
                    
        user_role = (
            self.db.query(UserRole)
            .filter(UserRole.user_id == user_id)
            .first()
        )

        if not user_role:
            raise HTTPException(status_code=404, detail="UserRole not found")

        user_role.role_id = request.role_id
        user_role.updated_at = datetime.now(timezone.utc)
        user.updated_at = datetime.now(timezone.utc)
        
        if request.deleted_at:
            user_role.deleted_at = datetime.now(timezone.utc)
        else:
            user_role.deleted_at = None
        
        self.db.commit()
        self.db.refresh(user)

        return {
            "user": user,
            "user_role": user_role,
            "agency_user": agency_user
        }
      
    
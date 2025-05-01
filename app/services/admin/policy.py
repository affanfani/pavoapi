from sqlalchemy.orm import Session

from app.models.users import User

from app.schemas.policy import PolicyDTO
from app.repository.policy_repository import PolicyRepository



class PolicyService:
    """
    Service class for managing Policies.
    """
    
    def __init__(self, repository: PolicyRepository):
        """
        Initialize the PolicyService with a repository.

        :param repository: Instance of PolicyRepository
        """
        self.repository = repository

    
    def update_policy(self, policy_uid: str, policy_info: PolicyDTO, session_data):
        """
        Updates an existing policy with the provided information.

        Args:
            policy_uid (str): The unique identifier of the policy to be updated.
            policy_info (PolicyDTO): An object containing the updated policy details.
            session_data: Session-specific data for the current operation (type unspecified).

        Returns:
            The result of the policy modification operation, as returned by the repository.
        """

        convert_policy_info = policy_info.dict()
        
        return self.repository.modify_policy(policy_uid, convert_policy_info)


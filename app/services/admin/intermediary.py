from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.intermediaries import (
    IntermediariesResponseDTO,
    ProviderDTO,
    IntermediaryDTO,
    IntermediaryApprovalRequestDTO
)
from app.repository.intermediary_repository import IntermediaryRepository


class IntermediaryServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db
        self.repository = IntermediaryRepository()

    def get_all_intermediaries(self) -> IntermediariesResponseDTO:
        query_str: str = '''
        SELECT 
            i.intermediary_uid,
            i.name AS intermediary_name, i.approved, 
            pi.reference AS provider_intermediary_reference,
            p.provider_uid,
            p.name AS provider_name,
            p.short_name AS provider_short_name
        FROM 
            intermediaries i
        INNER JOIN 
            provider_intermediaries pi ON i.intermediary_uid = pi.intermediary_uid
        INNER JOIN 
            providers p ON pi.provider_uid = p.provider_uid
        where
			pi.deleted_at is null
        ''' 

        results = self.db.execute(text(query_str)).fetchall()
        intermediaries_dict = {}

        for row in results:
            intermediary_uid = row.intermediary_uid
            if intermediary_uid not in intermediaries_dict:
                intermediaries_dict[intermediary_uid] = IntermediaryDTO(
                    uid=intermediary_uid,
                    name=row.intermediary_name,
                    approved=row.approved,
                    providers=[]
                )
            
            intermediaries_dict[intermediary_uid].providers.append(ProviderDTO(
                uid=row.provider_uid,
                name=row.provider_name,
                short_name=row.provider_short_name,
                reference=row.provider_intermediary_reference
            ))

        return IntermediariesResponseDTO(intermediaries=list(intermediaries_dict.values()))

    async def update_intermediary_approval(self, intermediary_uid: str, approval_request: IntermediaryApprovalRequestDTO):
        """
        Updates the approval status of a intermediary by delegating the operation to the repository layer.

        Args:
            intermediary_uid (str): Unique identifier of the intermediary to update.
            approval_request (IntermediaryApprovalRequestDTO): Data containing the new approval status.

        Returns:
            Any: Result returned by the repository after updating the intermediary.
        """
        payload = approval_request
        
        return await self.repository.update_intermediary_approval(intermediary_uid, payload)
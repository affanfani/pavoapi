from sqlalchemy import text
from sqlalchemy.orm import Session
# from typing import List

from app.schemas.intermediaries import (
    IntermediariesResponseDTO,
    ProviderDTO,
    IntermediaryDTO
)



class IntermediaryServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db

    def get_all_intermediaries(self) -> IntermediariesResponseDTO:
        query_str: str = '''
        SELECT
            i.intermediary_uid,
            i.name AS intermediary_name,
            i.approved AS intermediary_approved,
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
                    approved=bool(row.intermediary_approved) if row.intermediary_approved is not None else False,
                    providers=[]
                )
            
            intermediaries_dict[intermediary_uid].providers.append(ProviderDTO(
                uid=row.provider_uid,
                name=row.provider_name,
                short_name=row.provider_short_name,
                reference=row.provider_intermediary_reference
            ))

        return IntermediariesResponseDTO(intermediaries=list(intermediaries_dict.values()))
        
    def update_intermediary_approval(self, intermediary_uid: str, approved: bool):
        """Update the approval status of an intermediary
        
        Args:
            intermediary_uid: The UID of the intermediary to update
            approved: The new approval status
        """
        # Convert boolean to integer for database storage
        approved_value = 1 if approved else 0
        
        query = """
        UPDATE intermediaries
        SET approved = :approved
        WHERE intermediary_uid = :intermediary_uid
        """
        
        self.db.execute(
            text(query),
            {"approved": approved_value, "intermediary_uid": intermediary_uid}
        )
        self.db.commit()

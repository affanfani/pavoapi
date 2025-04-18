from sqlalchemy import text
from sqlalchemy.orm import Session
from app.schemas.carriers import (
    ProviderDTO,
    CarrierDTO,
    CarriersListResponseDTO,
)


class CarriersServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db

    def get_all_carriers(self) -> CarriersListResponseDTO:
        query: str = '''
            SELECT
                c.carrier_uid,
                c.name AS carrier_name,
                c.created_at AS carrier_created_at,
                c.approved AS carrier_approved,
                pc.provider_uid,
                pc.reference AS provider_reference,
                pc.created_at AS provider_carrier_created_at,
                pc.updated_at AS provider_carrier_updated_at,
                pc.deleted_at AS provider_carrier_deleted_at,
                p.name AS provider_name,
                p.short_name AS provider_short_name,
                p.references AS provider_references,
                p.created_at AS provider_created_at
            FROM
                carriers c
            LEFT JOIN provider_carriers pc ON c.carrier_uid = pc.carrier_uid
            LEFT JOIN providers p ON pc.provider_uid = p.provider_uid
            WHERE
                c.deleted_at IS NULL;


        '''

        result = self.db.execute(text(query)).fetchall()

        carriers = {}
        for row in result:
            carrier_uid = row.carrier_uid
            if carrier_uid not in carriers:
                carriers[carrier_uid] = CarrierDTO(
                    uid=carrier_uid,
                    name=row.carrier_name,
                    created_at=row.carrier_created_at,
                    approved=bool(row.carrier_approved) if row.carrier_approved is not None else False,
                    providers=[]
                )
            
            if row.provider_uid:
                provider = ProviderDTO(
                    uid=row.provider_uid,
                    name=row.provider_name,
                    short_name=row.provider_short_name,
                    reference=row.provider_reference
                )
                carriers[carrier_uid].providers.append(provider)

        return CarriersListResponseDTO(
            count=len(carriers),
            carriers=list(carriers.values())
        )
        
    def update_carrier_approval(self, carrier_uid: str, approved: bool):
        """Update the approval status of a carrier
        
        Args:
            carrier_uid: The UID of the carrier to update
            approved: The new approval status
        """
        # Convert boolean to integer for database storage
        approved_value = 1 if approved else 0
        
        query = """
        UPDATE carriers
        SET approved = :approved
        WHERE carrier_uid = :carrier_uid
        """
        
        self.db.execute(
            text(query),
            {"approved": approved_value, "carrier_uid": carrier_uid}
        )
        self.db.commit()
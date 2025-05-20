from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.carriers import (
    ProviderDTO,
    CarrierDTO,
    CarriersListResponseDTO,
    CarrierApprovalRequestDTO,  
)
from app.repository.carriers_repository import CarriersRepository


class CarriersServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db
        self.repository = CarriersRepository()

    def get_all_carriers(self) -> CarriersListResponseDTO:
        query: str = '''
            SELECT
                c.carrier_uid,
                c.name AS carrier_name,
                c.created_at AS carrier_created_at, c.approved, 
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
                    approved=row.approved,
                    created_at=row.carrier_created_at,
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
        
    async def update_carrier_approval(self, carrier_uid: str, approval_request: CarrierApprovalRequestDTO):
        """
        Updates the approval status of a carrier by delegating the operation to the repository layer.

        Args:
            carrier_uid (str): Unique identifier of the carrier to update.
            approval_request (CarrierApprovalRequestDTO): Data containing the new approval status.

        Returns:
            Any: Result returned by the repository after updating the carrier.
        """
        payload = approval_request
        
        return await self.repository.update_carrier_approval(carrier_uid, payload)
from datetime import datetime, timezone
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.carriers import (
    ProviderDTO,
    CarrierDTO,
    CarriersListResponseDTO,
    AdminCarrierDTO,
    CarrierApprovalRequestDTO,  
)
from app.utils.strings import generate_uid
from app.utils.exceptions import ExistsException, BadRequestException
from app.repository.carriers_repository import CarriersRepository
from app.utils.pavo_api import PavoAPI


class CarriersServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db
        self.pavo_api = PavoAPI()
        self.repository = CarriersRepository(self.pavo_api)

    def get_carriers(self) -> CarriersListResponseDTO:
        """
        Fetch all carriers and their associated providers.

        - Joins `carriers`, `provider_carriers`, and `providers` tables.
        - Groups provider data under each carrier.
        - Skips deleted carriers.

        Returns:
            CarriersListResponseDTO: Count and list of carriers with providers.
        """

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
    
    async def create_carrier(self, carrier_data: AdminCarrierDTO):
        """
        Create a new carrier with its address.

        - Checks for existing carriers at the same address.
        - Inserts the address first, followed by the carrier record.
        - Rolls back on failure and raises appropriate exceptions.

        Args:
            carrier_data (AdminCarrierDTO): Carrier and address information.

        Raises:
            ExistsException: If a carrier exists at the given address.
            BadRequestException: On unexpected database errors.

        Returns:
            None
        """
        
        record_query: str = """
            SELECT c.*
            FROM carriers c
            JOIN addresses a ON c.address_uid = a.address_uid
            WHERE a.address1 = :address
            AND a.city = :city
            AND a.state = :state
            AND a.zip = :zip;
        """
        record_result = self.db.execute(
            text(record_query),
            {
                "address": carrier_data.address.address1,
                "city": carrier_data.address.city,
                "state": carrier_data.address.state,
                "zip": carrier_data.address.zip
            },
        ).first()

        if record_result:
            raise ExistsException(detail="Carrier already exist at given address")
        try:
        # Insert address into addresses table
            address_uid = generate_uid("addr")
            insert_address = """
                INSERT INTO addresses (address_uid, address1, city, state, country, zip)
                VALUES (:uid, :address1, :city, :state, :country, :zip)
            """
            self.db.execute(
                text(insert_address),
                {
                    "uid": address_uid,
                    "address1": carrier_data.address.address1,
                    "city": carrier_data.address.city,
                    "state": carrier_data.address.state,
                    "zip": carrier_data.address.zip,
                    "country": "US"
                },
            )
            self.db.commit()
            self.db.flush()
            # Insert carrier using the newly inserted address
            carrier_uid = generate_uid("car")
            insert_carrier = """
                INSERT INTO carriers (carrier_uid, name, address_uid)
                VALUES (:uid, :name, :address_uid)
            """
            self.db.execute(
                text(insert_carrier),
                {
                    "uid": carrier_uid,
                    "name": carrier_data.insurance_company,
                    "address_uid": address_uid
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise BadRequestException(detail="An unexpected error occurred.")

        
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
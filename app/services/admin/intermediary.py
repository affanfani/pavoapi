from datetime import datetime
from app.utils.strings import generate_uid
from app.utils.exceptions import ExistsException, BadRequestException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.intermediaries import (
    IntermediariesResponseDTO,
    ProviderDTO,
    IntermediaryDTO,
    AdminIntermediaryDTO,
    IntermediaryApprovalRequestDTO
)
from app.repository.intermediary_repository import IntermediaryRepository
from app.utils.pavo_api import PavoAPI


class IntermediaryServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db
        self.pavo_api = PavoAPI()
        self.repository = IntermediaryRepository(self.pavo_api)

    def get_intermediaries(self) -> IntermediariesResponseDTO:
        """
        Fetch all intermediaries and their associated providers.

        Performs a LEFT JOIN between `intermediaries`, `provider_intermediaries`,
        and `providers` to return a nested structure of intermediaries and their
        corresponding provider data (if any).

        Returns:
            IntermediariesResponseDTO: A structured list of intermediaries with nested providers.
        """
        
        query_str: str = """
        SELECT 
            i.intermediary_uid,
            i.name AS intermediary_name, i.approved, 
            pi.reference AS provider_intermediary_reference,
            p.provider_uid,
            p.name AS provider_name,
            p.short_name AS provider_short_name
        FROM 
            intermediaries i
        LEFT JOIN provider_intermediaries pi ON i.intermediary_uid = pi.intermediary_uid
        LEFT JOIN providers p ON pi.provider_uid = p.provider_uid
        WHERE
            i.deleted_at IS NULL
        """

        results = self.db.execute(text(query_str)).fetchall()
        intermediaries = {}

        for row in results:
            intermediary_uid = row.intermediary_uid
            if intermediary_uid not in intermediaries:
                intermediaries[intermediary_uid] = IntermediaryDTO(
                    uid=intermediary_uid,
                    name=row.intermediary_name,
                    approved=row.approved,
                    providers=[]
                )

            # Only append provider info if it exists (LEFT JOIN may yield NULLs)
            if row.provider_uid:
                provider = ProviderDTO(
                    uid=row.provider_uid,
                    name=row.provider_name,
                    short_name=row.provider_short_name,
                    reference=row.provider_intermediary_reference,
                )
                intermediaries[intermediary_uid].providers.append(provider)

        return IntermediariesResponseDTO(intermediaries=list(intermediaries.values()))
    
    async def create_intermediary(self, intermediary_data: AdminIntermediaryDTO):
        """
        Create a new intermediary with associated address.

        This method:
        - Validates that the intermediary does not already exist at the given address.
        - Inserts a new address into the `addresses` table.
        - Inserts a new intermediary into the `intermediaries` table.

        Args:
            intermediary_data (AdminIntermediaryDTO): Data required to create the intermediary.

        Raises:
            ExistsException: If an intermediary already exists at the provided address.
            BadRequestException: If any unexpected database error occurs.
        """
        
        record_query: str = """
            SELECT i.*
            FROM intermediaries i
            JOIN addresses a ON i.address_uid = a.address_uid
            WHERE a.address1 = :address
            AND a.city = :city
            AND a.state = :state
            AND a.zip = :zip;
        """
        record_result = self.db.execute(
            text(record_query),
            {
                "address": intermediary_data.address.address1,
                "city": intermediary_data.address.city,
                "state": intermediary_data.address.state,
                "zip": intermediary_data.address.zip
            },
        ).first()

        if record_result:
            raise ExistsException(
                detail="intermediary already exists at given address"
            )
        try:
            # Insert address into addresses table
            address_uid = generate_uid("addr")
            insert_address = """
                INSERT INTO addresses (address_uid, address1, address2, city, state, country, zip, created_at)
                VALUES (:uid, :address1, :address2, :city, :state, :country, :zip, :created_at)
            """
            now = datetime.utcnow()
            self.db.execute(
                text(insert_address),
                {
                    "uid": address_uid,
                    "address1": intermediary_data.address.address1,
                    "address2": intermediary_data.address.address2
                    if intermediary_data.address.address2
                    else None,
                    "city": intermediary_data.address.city,
                    "state": intermediary_data.address.state,
                    "zip": intermediary_data.address.zip,
                    "country": "US",
                    "created_at": now
                },
            )
            # Insert carrier using the newly inserted address
            intermediary_uid = generate_uid("int")
            insert_carrier = """
                INSERT INTO intermediaries (intermediary_uid, name, address_uid, created_at, approved)
                VALUES (:uid, :name, :address_uid, :created_at, :approved)
            """
            self.db.execute(
                text(insert_carrier),
                {
                    "uid": intermediary_uid,
                    "name": intermediary_data.name,
                    "address_uid": address_uid,
                    "created_at": now,
                    "approved": 1,
                },
            )
            self.db.commit()
        except Exception:
            self.db.rollback()
            raise BadRequestException(detail="An unexpected error occurred.")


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
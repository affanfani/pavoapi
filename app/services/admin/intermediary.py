from datetime import datetime
from app.utils.strings import generate_uid
from app.utils.exceptions import ExistsException, BadRequestException
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.intermediaries import (
    IntermediariesResponseDTO,
    ProviderDTO,
    IntermediaryDTO,
    AdminIntermediaryDTO
)



class IntermediaryServices:
    def __init__(self, db: Session = None) -> None:
        self.db = db

    def get_intermediaries(self) -> IntermediariesResponseDTO:
        query_str: str = '''
        SELECT 
            i.intermediary_uid,
            i.name AS intermediary_name,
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
                    providers=[]
                )
            
            intermediaries_dict[intermediary_uid].providers.append(ProviderDTO(
                uid=row.provider_uid,
                name=row.provider_name,
                short_name=row.provider_short_name,
                reference=row.provider_intermediary_reference
            ))

        return IntermediariesResponseDTO(intermediaries=list(intermediaries_dict.values()))
    
    async def create_intermediary(self, intermediary_data: AdminIntermediaryDTO):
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

            print(
                "-->",
                {
                    "uid": intermediary_uid,
                    "name": intermediary_data.name,
                    "address_uid": address_uid,
                    "created_at": now,
                    "approved": 1,
                },
            )
            # self.db.commit()
        except Exception:
            self.db.rollback()
            raise BadRequestException(detail="An unexpected error occurred.")


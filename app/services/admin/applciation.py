from sqlalchemy import text
from sqlalchemy.orm import Session
from app.schemas.application import (
    AdminApplicationResponseDTO,
    AdminApplicationsListResponseDTO,
    AdminInsuredDTO,
    AdminCarrierDTO,
    AdminPartnerDTO,
    AdminAgencyDTO

    
    # AdminApplicationsRequestDTO
)


class ApplicationService:
    def __init__(self, db: Session = None):
        self.db = db

    async def get_all_application(self, offset: None, limit: None) -> AdminApplicationsListResponseDTO:
        query_str = '''
                WITH latest_version AS (
                    SELECT 
                        application_uid,
                        MAX(version_id) AS max_version_id
                    FROM 
                        applications
                    GROUP BY 
                        application_uid
                ),
                latest_status AS (
                    SELECT 
                        application_id, 
                        status, 
                        created_at, 
                        updated_at,
                        ROW_NUMBER() OVER (PARTITION BY application_id ORDER BY created_at DESC) as rn
                    FROM 
                        application_statuses
                ),
                selected_quotes AS (
                    SELECT 
                        application_id, 
                        COUNT(*) AS selected_quotes_count
                    FROM 
                        quotes
                    WHERE 
                        status = 'selected'
                    GROUP BY 
                        application_id
                )
                SELECT 
                    a.id,
                    a.application_uid,
                    a.version_id,
                    a.custom_guid,
                    a.application_type,
                    a.partner_uid,
                    p.name AS partner_name,
                    a.agency_uid,
                    ag.name AS agency_name,
                    a.insured_uid,
                    i.name AS insured_name,
                    a.carrier_uid,
                    c.name AS carrier_name,
                    a.abandoned,
                    a.broker_signature_email,
                    a.insured_signature_email,
                    a.broker_email,
                    a.created_at,
                    a.updated_at,
                    a.deleted_at,
                    s.status, -- Latest status
                    s.created_at AS status_created_at,
                    s.updated_at AS status_updated_at,
                    COALESCE(q.selected_quotes_count, 0) AS selected_quotes
                FROM 
                    applications a
                INNER JOIN
                    latest_version lv ON a.application_uid = lv.application_uid AND a.version_id = lv.max_version_id
                LEFT JOIN 
                    agencies ag ON a.agency_uid = ag.agency_uid
                LEFT JOIN 
                    insureds i ON a.insured_uid = i.insured_uid
                LEFT JOIN 
                    partners p ON a.partner_uid = p.partner_uid
                LEFT JOIN 
                    carriers c ON a.carrier_uid = c.carrier_uid
                LEFT JOIN 
                    latest_status s ON a.id = s.application_id AND s.rn = 1
                LEFT JOIN 
                    selected_quotes q ON a.id = q.application_id
                ORDER BY a.created_at ASC;
        '''

    
        
    

        # Apply ordering by creation date in descending order
        query_str += " ORDER BY a.created_at DESC"

        # Apply pagination
        if limit is not None:
            query_str += " LIMIT :limit"
        if offset is not None:
            query_str += " OFFSET :offset"
        query_str += ";"
        params = {
            "limit": limit,
            "offset": offset
        }

        # Execute the raw SQL query
        query = self.db.execute(
            text(query_str),
            params,
        )

        # # Fetch all records
        applications = query.fetchall()
        applications_list = []
        for application in applications:
            
            insured_dto = AdminInsuredDTO(
            uid=application.insured_uid,
            name=application.insured_name
        )

            partner_dto = AdminPartnerDTO(
                uid=application.partner_uid,
                name=application.partner_name
            )

            agency_dto = AdminAgencyDTO(
                uid=application.agency_uid,
                name=application.agency_name
            )

            carrier_dto = AdminCarrierDTO(
                uid=application.carrier_uid,
                name=application.carrier_name
            ) if application.carrier_uid else None

            # Create the Application DTO
            application_dto = AdminApplicationResponseDTO(
                id=application.id,
                uid=application.application_uid,
                type=application.application_type,
                version=application.version_id,
                partner=partner_dto,
                agency=agency_dto,
                insured=insured_dto,
                carrier=carrier_dto,
                status=application.status,
                status_created_at=application.status_created_at,  
                status_updated_at=application.status_updated_at,  
                broker_signature_email=application.broker_signature_email,
                insured_signature_email=application.insured_signature_email,
                abandoned=bool(application.abandoned),
                created_at=application.created_at,
                updated_at=application.updated_at if application.updated_at else None,  
                is_deleted=application.deleted_at is not None,  
                selected_quotes=application.selected_quotes,  
            )

            applications_list.append(application_dto)

        return AdminApplicationsListResponseDTO(
            count=len(applications_list),
            applications=applications_list
)


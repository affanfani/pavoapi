import json
from sqlalchemy import text
from datetime import datetime
from sqlalchemy.orm import Session
from app.utils.aws import generate_presigned_url, upload_to_s3
from app.models.accepted_quotes import AcceptedQuote
import ast
from app.schemas.application import (
    AdminApplicationResponseDTO,
    AdminApplicationsListResponseDTO,
    AdminInsuredDTO,
    AdminCarrierDTO,
    AdminPartnerDTO,
    AdminAgencyDTO,
    AdminPolicyIdDTO,
    AdminQuoteIdDTO,
    AdminApplicationDTO,
    AdminInsuredIdDTO,
    AdminAddressIdDTO,
    AdminCarrierIdDTO,
    AdminIntermediaryIdDTO,
    AdminLineOfBusinessIdDTO,
    AdminProviderIdDTO,
    AdminFeeDTO,
    AdminUpdateApplication,
    AdminExternalIdentifier,
    AdminAcceptIdentifier,
    AdminUpdateQuoteStatusDTO,
    AdminFileIdDTO,
    AdminEndorsementIdDTO,
    EndorsementRequestDTO,
    PolicyEndorsementDTO
)
from app.schemas.insured import InsuredDTO
from fastapi import HTTPException
from app.utils.exceptions import PassthroughException, InternalException
from app.utils.pavo_api import PavoAPI
from app.repository.application_repository import ApplicationRepository
from app.core.log import logger


class ApplicationService:
    def __init__(self, db: Session = None):
        self.db = db
        self.api = PavoAPI()
        self.repository = ApplicationRepository(self.api)

    async def _get_file_presigned_url(self, file_name: str) -> str:
        """
        Helper method to get presigned URL for a file with error handling and logging.
        
        Args:
            file_name (str): Name of the file to generate URL for
            
        Returns:
            str: Presigned URL or None if generation fails
        """
        try:
            presigned_url = await generate_presigned_url(file_name)
            if not presigned_url:
                logger.warning(f"Failed to generate presigned URL for file: {file_name}")
            return presigned_url
        except Exception as e:
            logger.error(f"Error generating presigned URL for file {file_name}: {str(e)}")
            return None

    async def get_all_application(
        self, offset: int = None, limit: int = None
    ) -> AdminApplicationsListResponseDTO:
        query_str = """
                WITH latest_version AS (
                SELECT
                    application_uid,
                    MAX(version_id) AS max_version_id
                FROM
                    applications
                GROUP BY
                    application_uid
            ),
            version_1_created_at AS (
                SELECT
                    application_uid,
                    created_at
                FROM
                    applications
                WHERE
                    version_id = 1
            ),
            latest_status AS (
                SELECT
                    application_id,
                    status,
                    created_at,
                    updated_at,
                    ROW_NUMBER() OVER (PARTITION BY application_id ORDER BY created_at DESC) AS rn
                FROM
                    application_statuses
            ),
            selected_quotes AS (
                SELECT
                    application_id,
                    COUNT(*) AS selected_quotes_count,
                    quote_id
                FROM
                    quotes
                WHERE
                    status IN ('selected', 'accepted')
                GROUP BY
                    application_id
            ), 
            selected_providers AS (
				SELECT                     
					qt.application_id,
                    qt.external_identifiers, 
                    qt.status as quote_status, 
					pr.name as finance_company, 
                    pr.provider_uid
                FROM
					providers pr
                LEFT JOIN
					quotes qt ON pr.provider_uid = qt.provider_uid 
                WHERE qt.status = 'accepted' 
                GROUP BY
                    qt.application_id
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
                a.broker_email,
                a.insured_signature_email,
                a.broker_email,
                a.created_at,
                a.updated_at,
                a.deleted_at,
                s.status, -- Latest status
                s.created_at AS status_created_at,
                s.updated_at AS status_updated_at,
                COALESCE(q.selected_quotes_count, 0) AS selected_quotes,
                q.quote_id, 
                pr.external_identifiers,
                pr.quote_status, 
                pr.finance_company, 
                v1.created_at AS version_1_created_at
            FROM
                applications a
            INNER JOIN
                latest_version lv ON a.application_uid = lv.application_uid AND a.version_id = lv.max_version_id
            INNER JOIN
                version_1_created_at v1 ON a.application_uid = v1.application_uid
            LEFT JOIN
                agencies ag ON a.agency_uid = ag.agency_uid AND ag.deleted_at IS NULL
            LEFT JOIN
                insureds i ON a.insured_uid = i.insured_uid AND i.deleted_at IS NULL
            LEFT JOIN
                partners p ON a.partner_uid = p.partner_uid AND p.deleted_at IS NULL
            LEFT JOIN
                carriers c ON a.carrier_uid = c.carrier_uid AND c.deleted_at IS NULL
            INNER JOIN
                latest_status s ON a.id = s.application_id AND s.rn = 1
            LEFT JOIN
                selected_quotes q ON a.id = q.application_id 
            LEFT JOIN 
                selected_providers pr ON a.id = pr.application_id     
            WHERE
                s.status IS NOT NULL
                AND EXISTS (
                    SELECT 1
                    FROM application_statuses
                    WHERE application_id = a.id AND status = s.status
                )
                AND a.deleted_at IS NULL
            ORDER BY
                v1.created_at DESC
        """

        # Apply pagination
        if limit is not None:
            query_str += " LIMIT :limit"
        if offset is not None:
            query_str += " OFFSET :offset"
        query_str += ";"
        params = {"limit": limit, "offset": offset}

        # Execute the raw SQL query
        query = self.db.execute(
            text(query_str),
            params,
        )

        # Fetch all records
        applications = query.fetchall()
        applications_list = []
        for application in applications:
            insured_dto = AdminInsuredDTO(
                uid=application.insured_uid, name=application.insured_name
            )

            partner_dto = AdminPartnerDTO(
                uid=application.partner_uid, name=application.partner_name
            )

            agency_dto = AdminAgencyDTO(
                uid=application.agency_uid, name=application.agency_name
            )

            carrier_dto = (
                AdminCarrierDTO(
                    uid=application.carrier_uid, name=application.carrier_name
                )
                if application.carrier_uid
                else None
            )
            
            raw_identifiers = application.external_identifiers
            external_ids = None
            
            if raw_identifiers:
                if isinstance(raw_identifiers, (dict, list)):                    
                    external_ids = json.dumps(raw_identifiers)
                    
                elif isinstance(raw_identifiers, str):
                    try:                        
                        parsed = json.loads(raw_identifiers.replace("'", '"'))
                        external_ids = json.dumps(parsed)
                    except Exception:                        
                        external_ids = raw_identifiers                    
                else:
                    external_ids = None
            else:
                external_ids = None       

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
                broker_email=application.broker_email,
                insured_signature_email=application.insured_signature_email,
                abandoned=bool(application.abandoned),
                created_at=application.created_at,
                updated_at=application.updated_at if application.updated_at else None,
                is_deleted=application.deleted_at is not None,
                selected_quotes=application.selected_quotes,
                finance_company=application.finance_company,
                external_identifiers=external_ids,
                quote_id=application.quote_id,
            )

            applications_list.append(application_dto)

        return AdminApplicationsListResponseDTO(
            count=len(applications_list), applications=applications_list
        )
        

    async def get_application_by_id(self, application_id: int) -> AdminApplicationDTO:

        logger.info("Fetching application admin details", extra={"application_id": application_id})
        # Query to get application, policy, and insured details
        query_applications: str = """
            WITH latest_status AS (
                SELECT 
                    application_id, 
                    status, 
                    created_at, 
                    updated_at,
                    ROW_NUMBER() OVER (PARTITION BY application_id ORDER BY created_at DESC) AS rn
                FROM 
                    application_statuses
                WHERE 
                    status IS NOT NULL
            )
            SELECT 
                a.id AS application_id,
                a.application_uid,
                a.version_id,
                a.custom_guid,
                a.application_type,
                a.agency_uid,
                ag.name AS agency_name,
                a.insured_uid,
                a.abandoned,
                a.broker_signature_email,
                a.insured_signature_email,
                a.broker_email,
                a.created_at AS application_created_at,
                a.updated_at AS application_updated_at,
                a.deleted_at AS application_deleted_at,
                i.insured_uid,
                i.name AS insured_name,
                i.dba AS insured_dba,
                i.business_address_uid,
                i.contact_uid,
                c.name AS contact_name,
                c.email AS contact_email,
                c.phone AS contact_phone,
                c.fax AS contact_fax,
                ba.address1 AS business_address1,
                ba.address2 AS business_address2,
                ba.zip AS business_zip,
                ba.city AS business_city,
                ba.state AS business_state,
                ba.country AS business_country,
                pcy.policy_uid,
                pcy.policy_number,
                pcy.line_of_business_uid,
                pcy.effective_date,
                pcy.expiration_date,
                pcy.premium,
                pcy.minimum_earned_percent,
                pcy.policy_term,
                pcy.policy_term_unit,
                pcy.has_short_rate_terms,
                pcy.has_filings,
                pcy.days_to_cancel,
                pcy.auditable_policy,
                pcy.created_at,
                pcy.updated_at,
                s.status AS application_status,
                s.created_at AS status_created_at,
                s.updated_at AS status_updated_at,
                car.carrier_uid,
                car.name AS carrier_name,         
                car.state AS carrier_state,
                lob.name AS line_of_business_name,
                intm.intermediary_uid AS intermediary_uid,
                intm.name AS intermediary_name,
                f.amount AS fee_amount,
                ft.name AS fee_type_name 
            FROM 
                applications a
            INNER JOIN 
                insureds i ON a.insured_uid = i.insured_uid AND i.deleted_at IS NULL
            LEFT JOIN 
                contacts c ON i.contact_uid = c.contact_uid AND c.deleted_at IS NULL
            LEFT JOIN 
                addresses ba ON i.business_address_uid = ba.address_uid AND ba.deleted_at IS NULL
            LEFT JOIN 
                policies pcy ON a.id = pcy.application_id AND pcy.deleted_at IS NULL
            INNER JOIN 
                latest_status s ON a.id = s.application_id AND s.rn = 1
            LEFT JOIN
                agencies ag ON a.agency_uid = ag.agency_uid AND ag.deleted_at IS NULL
            LEFT JOIN
                carriers car ON pcy.carrier_uid = car.carrier_uid AND car.deleted_at IS NULL
            LEFT JOIN
                lines_of_business lob ON pcy.line_of_business_uid = lob.line_of_business_uid AND lob.deleted_at IS NULL
            LEFT JOIN
                policy_intermediaries pi ON pcy.policy_uid = pi.policy_uid AND pi.deleted_at IS NULL
            LEFT JOIN
                intermediaries intm ON pi.intermediary_uid = intm.intermediary_uid AND intm.deleted_at IS NULL
            LEFT JOIN 
                policy_fees pf ON pcy.policy_uid = pf.policy_uid AND pf.deleted_at IS NULL
            LEFT JOIN 
                fees f ON pf.fee_id = f.id AND f.deleted_at IS NULL
            LEFT JOIN 
                fee_types ft ON f.fee_type_id = ft.id AND ft.deleted_at IS NULL
            WHERE 
                a.id = :application_id
                AND a.deleted_at IS NULL
                AND EXISTS (SELECT 1 FROM application_statuses WHERE application_id = a.id)
        """

        result = self.db.execute(
            text(query_applications), {"application_id": application_id}
        )
        applications = result.mappings().fetchall()

        if not applications:
            raise HTTPException(status_code=404, detail="Application not found")

        # Query to get quote details
        query_quote: str = """
            SELECT
                qt.quote_uid,
                qt.quote_id,
                qt.external_identifiers,
                qt.apr,
                qt.interest_rate,
                qt.finance_charge,
                qt.fee,
                qt.due_at_signing,
                qt.amount_financed,
                qt.payment_amount,
                qt.number_of_payments,
                qt.first_payment_due,
                qt.quote_url,
                qt.status AS quote_status,
                p.provider_uid,
                p.name AS provider_name
            FROM
                quotes qt
            LEFT JOIN 
                providers p ON qt.provider_uid = p.provider_uid AND p.deleted_at IS NULL
            WHERE 
                qt.application_id = :application_id
                AND qt.deleted_at IS NULL
        """

        quote_result = self.db.execute(
            text(query_quote), {"application_id": application_id}
        )
        quotes_data = quote_result.mappings().fetchall()


        # fetching the files of quote accepted
        accepted_quotes = (
            self.db.query(AcceptedQuote)
            .filter(AcceptedQuote.application_uid == applications[0].application_uid)
            .all()
        )

        # Initialize file list
        file_list = []
        logger.info("Accepted quotes fetched in admin", extra={"accepted_quotes": accepted_quotes})
        for accepted_quote in accepted_quotes:
            # Use consistent filename generation
            filename = self.get_pfa_filename(accepted_quote.quote_uid)
            logger.info("Generated filename for accepted quote", extra={"filename_signed": filename})
            presigned_url = await self._get_file_presigned_url(filename)

            if presigned_url:  # Only add if URL generation succeeded
                file_list.append(
                    AdminFileIdDTO(
                        name=filename,
                        file_type="Signed PFA",
                        created_at=accepted_quote.created_at,
                        url=presigned_url,
                    )
                )

        else:
            presigned_url = None
            file_dto = None

        # get all the file uploaded
        url = "/applications/" + applications[0].application_uid + "/files"

        response = self.api.make_request("GET", url)
        if response.status_code == 200:
            files_data = response.json()
            logger.info("files data in admin", extra={"files_data": files_data})

            # Append all files from the response to file_list
            for file in files_data["files"]:
                presigned_url = await self._get_file_presigned_url(file["name"])
                if presigned_url:  # Only add if URL generation succeeded
                    file_dto = AdminFileIdDTO(
                        id=file["id"],
                        name=file["name"],
                        file_type=file["type"],
                        created_at=file["createdAt"],
                        url=presigned_url,
                    )
                    file_list.append(file_dto)


        policies = []
        quotes = []

        # Handling policies and fees
        for app in applications:
            if app.policy_uid and not any(
                p.policy_uid == app.policy_uid for p in policies
            ):
                carrier = (
                    AdminCarrierIdDTO(uid=app.carrier_uid, name=app.carrier_name)
                    if app.carrier_uid
                    else None
                )
                line_of_business = (
                    AdminLineOfBusinessIdDTO(
                        uid=app.line_of_business_uid, name=app.line_of_business_name
                    )
                    if app.line_of_business_uid
                    else None
                )
                intermediary = (
                    AdminIntermediaryIdDTO(
                        uid=app.intermediary_uid, name=app.intermediary_name
                    )
                    if app.intermediary_uid
                    else None
                )

                fees = [
                    AdminFeeDTO(fee_type_name=f.fee_type_name, fee_amount=f.fee_amount)
                    for f in applications
                    if f.policy_uid == app.policy_uid
                ]

                policy = AdminPolicyIdDTO(
                    policy_uid=app.policy_uid,
                    policy_number=app.policy_number,
                    line_of_business=line_of_business,
                    intermediary=intermediary,
                    effective_date=app.effective_date,
                    expiration_date=app.expiration_date,
                    carrier=carrier,
                    premium=app.premium,
                    minimum_earned_percent=app.minimum_earned_percent,
                    policy_term=app.policy_term,
                    policy_term_unit=app.policy_term_unit,
                    has_short_rate_terms=app.has_short_rate_terms,
                    days_to_cancel=app.days_to_cancel,
                    has_filings=app.has_filings,
                    auditable_policy=app.auditable_policy,
                    created_at=app.created_at,
                    updated_at=app.updated_at,
                    fees=fees,
                )
                policies.append(policy)

        # Handling quotes
        for q in quotes_data:
            if q.quote_uid and not any(qt.quote_uid == q.quote_uid for qt in quotes):
                quote = AdminQuoteIdDTO(
                    quote_uid=q.quote_uid,
                    quote_id=q.quote_id,
                    provider=AdminProviderIdDTO(
                        uid=q.provider_uid, name=q.provider_name
                    ),
                    external_identifiers=q.external_identifiers,
                    apr=q.apr,
                    interest_rate=q.interest_rate,
                    finance_charge=q.finance_charge,
                    fee=q.fee,
                    due_at_signing=q.due_at_signing,
                    amount_financed=q.amount_financed,
                    payment_amount=q.payment_amount,
                    number_of_payments=q.number_of_payments,
                    first_payment_due=q.first_payment_due,
                    quote_url=q.quote_url,
                    status=q.quote_status,
                )
                quotes.append(quote)

        endorsements = self.get_endorsements_by_application_id(application_id)


        # Handling insured details
        insured = AdminInsuredIdDTO(
            insured_uid=applications[0].insured_uid,
            name=applications[0].insured_name,
            dba=applications[0].insured_dba,
            business_address_uid=applications[0].business_address_uid,
            contact_uid=applications[0].contact_uid,
            contact_name=applications[0].contact_name,
            contact_email=applications[0].contact_email,
            contact_phone=applications[0].contact_phone,
            contact_fax=applications[0].contact_fax,
            business_address=AdminAddressIdDTO(
                address1=applications[0].business_address1,
                address2=applications[0].business_address2,
                zip=applications[0].business_zip,
                city=applications[0].business_city,
                state=applications[0].business_state,
                country=applications[0].business_country,
            ),
        )

        # Create the AdminApplicationDTO
        response_dto = AdminApplicationDTO(
            id=applications[0].application_id,
            application_uid=applications[0].application_uid,
            version_id=applications[0].version_id,
            custom_guid=applications[0].custom_guid,
            application_type=applications[0].application_type,
            agency_uid=applications[0].agency_uid,
            agency_name=applications[0].agency_name,
            insured_uid=applications[0].insured_uid,
            abandoned=applications[0].abandoned,
            broker_signature_email=applications[0].broker_signature_email,
            insured_signature_email=applications[0].insured_signature_email,
            broker_email=applications[0].broker_email,
            created_at=applications[0].application_created_at,
            updated_at=applications[0].application_updated_at,
            deleted_at=applications[0].application_deleted_at,
            insured=insured,
            policies=policies,
            quotes=quotes,
            file=file_list,
            endorsements=endorsements,
            application_status=applications[0].application_status,
            status_created_at=applications[0].status_created_at,
            status_updated_at=applications[0].status_updated_at,
        )

        return response_dto

    async def activate_application(
        self, application_id: int, account_number: str
    ) -> AdminAcceptIdentifier:
        url = "/applications/status/"

        application = self.db.execute(
            text("SELECT * FROM applications WHERE id = :application_id"),
            {"application_id": application_id},
        ).fetchone()

        application_uid = application.application_uid if application else None
        
        body_data = {
            "uid": str(application_uid),
            "status": "activated",
        }
        # Make the API request to update the application status
        self.api.make_request("PATCH", url, body_data=body_data)

        # Check if account_number is valid
        if not account_number:
            raise HTTPException(status_code=400, detail="Account number is required.")

        # Fetch the external_identifiers for the application_id where status is 'accepted'
        query = """
        SELECT external_identifiers
        FROM quotes
        WHERE application_id = :application_id
        AND status = 'accepted'
        AND deleted_at IS NULL;
        """

        result = self.db.execute(text(query), {"application_id": application_id})
        external_identifier = None
        for row in result:
            external_identifier = ast.literal_eval(row[0])

        if external_identifier is None:
            raise HTTPException(
                status_code=404, detail="No accepted quote found for this application."
            )

        # Update the external_identifiers with the new account number
        external_identifier["AccountNumber"] = account_number

        # Convert the updated external_identifiers back to a string format for storage
        updated_external_identifiers = str(external_identifier)

        # SQL query to update the external_identifiers in the quotes table
        update_query = """
        UPDATE quotes
        SET external_identifiers = :updated_external_identifiers
        WHERE application_id = :application_id
        AND status = 'accepted';
        """
        try:
            self.db.execute(
                text(update_query),
                {
                    "updated_external_identifiers": updated_external_identifiers,
                    "application_id": application_id,
                },
            )
            self.db.commit()  # Commit the transaction to save changes
        except Exception:
            self.db.rollback()  # Rollback in case of an error
            raise HTTPException(
                status_code=500, detail="Error updating external identifiers."
            )

        # Prepare the response DTO
        admin_update_application = AdminUpdateApplication(AccountNumber=account_number)
        admin_external_identifier = AdminExternalIdentifier(
            import_id=external_identifier.get("import_id"),
            QuoteNumber=external_identifier.get("QuoteNumber"),
        )
        admin_accept_identifier = AdminAcceptIdentifier(
            admin_update_application=admin_update_application,
            admin_external_identifier=admin_external_identifier,
        )

        return admin_accept_identifier

    async def application_quote_status_update(
        self, application_id: int, quote_uid: str, new_status: str
    ) -> AdminUpdateQuoteStatusDTO:
        # Fetch the current statuses for all quotes for the given application
        query: str = """
        SELECT 
            quote_uid,
            status
        FROM 
            quotes
        WHERE 
            application_id = :application_id
            AND deleted_at IS NULL
        """

        result = self.db.execute(text(query), {"application_id": application_id})

        accepted_count = 0
        selected_count = 0
        current_quote_status = None

        for row in result:
            current_quote_uid, status = row

            if current_quote_uid == quote_uid:
                current_quote_status = status

            if status == "accepted":
                accepted_count += 1
            if status == "selected":
                selected_count += 1

        # Prevent update if the quote is already in the target status
        if current_quote_status == new_status:
            raise HTTPException(
                status_code=400, detail=f"Quote is already in '{new_status}' status."
            )

        # Check for maximum of 3 quotes in "selected" status or 1 accepted + 2 selected quotes
        if current_quote_status == "created" and (
            (accepted_count == 1 and selected_count == 2) or selected_count >= 3
        ):
            if new_status == "accepted":
                raise HTTPException(
                    status_code=400, detail="Only one quote can be accepted."
                )
            elif new_status == "selected":
                raise HTTPException(
                    status_code=400, detail="No more quotes can be selected."
                )

        # Check if the update violates the 'accepted' constraint
        if new_status == "accepted":
            if accepted_count > 0 and current_quote_status == "selected":
                raise HTTPException(
                    status_code=400, detail="Only one quote can be accepted."
                )

        # Check for maximum of 3 quotes in "selected" status
        if new_status == "selected":
            if selected_count >= 3:
                raise HTTPException(
                    status_code=400, detail="No more quotes can be selected."
                )

        # Proceed to update the quote status
        update_quote: str = """
        UPDATE quotes
        SET 
            status = :new_status,
            updated_at = NOW()
        WHERE 
            quote_uid = :quote_uid
            AND application_id = :application_id
        """

        try:
            self.db.execute(
                text(update_quote),
                {
                    "new_status": new_status,
                    "quote_uid": quote_uid,
                    "application_id": application_id,
                },
            )
            self.db.commit()
        except Exception as e:
            self.db.rollback()
            raise HTTPException(
                status_code=500, detail=f"Error updating quote status: {str(e)}"
            )

        return AdminUpdateQuoteStatusDTO(status=new_status)

    async def void_application(self, application_id: int):
        url = "/applications/status/"

        body_data = {
            "uid": str(application_id),
            "status": "voided",
        }
        try:
            # Make the API request to update the application status
            response = await self.api.make_request("PATCH", url, body_data=body_data)

            if response.status_code == 204:
                return {"message": "success"}
            else:
                return {"message": "fail", "details": response.text}

        except Exception as e:
            return {"message": "fail", "error": str(e)}

    async def update_application_status(self, application_uid: int, status: str):
        url: str = "/applications/status/"
        
        body_data = {
            "uid": str(application_uid),
            "status": status,
        }
        try:
            # Make the API request to update the application status
            response = await self.api.make_request("PATCH", url, body_data=body_data)

            if response.status_code == 204:
                return {"message": "success"}
            else:
                return {"message": "fail", "details": response.text}

        except Exception as e:
            return {"message": "fail", "error": str(e)}

    async def upload_file(self, application_id, file):
        url = "/applications/files"

        try:
            upload_response = await upload_to_s3(file)
            file_url = await generate_presigned_url(upload_response["fileName"])
        except Exception:
            print("Failed to upload file to S3")
            raise InternalException()


        uid_query = '''
        SELECT application_uid 
        FROM applications
        WHERE id = :application_id
        '''     
        result = self.db.execute(text(uid_query), {"application_id": application_id}).fetchone()

        if not result:
            print("No application found with the given ID")
            raise InternalException()

        application_uid = result.application_uid

        body = {
            "application_uid": application_uid,
            "name": file.filename,
            "type": "Signed PFA",
            "url": file_url,
        }


        response = self.api.make_request("POST", url, body)
        if response.status_code == 200:
            return response.json()
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)

    async def get_application_files(self, application_id: str):
        """
        Get all files for an application.
        
        Parameters:
        - application_uid: The UID of the application
        
        Returns:
        - A list of files associated with the application
        
        Raises:
        - HTTPException: If there's an error getting the files
        """
        # First, get the application ID from the application UID
        query = """
        SELECT id FROM applications
        WHERE id = :id
        """
        
        result = self.db.execute(text(query), {"id": application_id})
        application = result.fetchone()
        
        if not application:
            raise HTTPException(status_code=404, detail="Application not found")
        
        application_id = application[0]
        
        # Get all files for the application
        query = """
        SELECT * FROM application_files
        WHERE application_id = :application_id
        """
        
        result = self.db.execute(text(query), {"application_id": application_id})
        files = result.mappings().fetchall()
        
        # Generate presigned URLs for each file
        file_list = []
        for file in files:
            presigned_url = await self._get_file_presigned_url(file.name)
            if presigned_url:  # Only add if URL generation succeeded
                file_dto = {
                    "id": file.id,
                    "name": file.name,
                    "type": file.type,
                    "createdAt": file.created_at,
                    "url": presigned_url
                }
                file_list.append(file_dto)
        
        return {"files": file_list}
    
    def update_insured_details_admin(self, insured_uid: str, insured_info: InsuredDTO):
        """
        Updates the details of an insured user in the application.
        This method sends a PATCH request to update the application details for a specific insured user
        identified by their unique identifier. The updated details are provided in the form of an
        InsuredDTO object, which is converted to a dictionary before being sent in the request.
        insured_info (InsuredDTO): An object containing the updated application details.
        PassthroughException: Raised if the API request fails, containing the status code and
                                response text from the API.
        """
        insured_info = insured_info.dict()
        insured_info["addresses"]["risk_matches_business_address"] = True

        response = self.api.make_request("PATCH", f"/applications/{insured_uid}", insured_info)

        if response.status_code == 200:
            data = response.json()
            return data
        else:
            print(f"Failed to get data. Status code: {response.status_code}, Response: {response.text}")
            raise PassthroughException(response.status_code, response.text)
            
    async def update_file_type(self, file_id: int, file_type: str):
        """
        Updates the file type of an application file.
        
        Parameters:
        - file_id: The ID of the file to update
        - file_type: The new file type
        
        Returns:
        - The updated file information
        
        Raises:
        - HTTPException: If the file is not found or if there's an error updating the file
        """
        from sqlalchemy import text
        from fastapi import HTTPException
        from app.utils.aws import generate_presigned_url
        
        # First, check if the file exists
        query = """
        SELECT * FROM application_files
        WHERE id = :file_id
        """
        
        result = self.db.execute(text(query), {"file_id": file_id})
        file = result.mappings().fetchone()
        
        if not file:
            raise HTTPException(status_code=404, detail="File not found")
        
        # Update the file type
        update_query = """
        UPDATE application_files
        SET type = :file_type
        WHERE id = :file_id
        """
        
        try:
            self.db.execute(
                text(update_query),
                {
                    "file_id": file_id,
                    "file_type": file_type
                }
            )
            self.db.commit()
            
            # Get the updated file information
            select_query = """
            SELECT * FROM application_files
            WHERE id = :file_id
            """
            
            result = self.db.execute(text(select_query), {"file_id": file_id})
            updated_file = result.mappings().fetchone()
            
            if not updated_file:
                raise HTTPException(status_code=404, detail="File not found after update")
            
            # Generate a presigned URL for the file
            presigned_url = await generate_presigned_url(updated_file.name)
            
            # Return the updated file information
            return {
                "id": updated_file.id,
                "name": updated_file.name,
                "file_type": updated_file.type,
                "created_at": updated_file.created_at,
                "url": presigned_url
            }
            
        except Exception as e:
            self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Error updating file type: {str(e)}")
        
    def get_endorsements_by_application_id(self, application_id: int) -> list[AdminEndorsementIdDTO]:
        query = """ 
            SELECT
                e.endorsement_uid,
                ep.id AS endorsement_policy_id,
                 ep.policy_uid,
                ep.effective_date,
                ep.premium,
                ep.created_at AS endorsement_created_at,
                ep.updated_at AS endorsement_updated_at,
                f.amount AS fee_amount,
                ft.name AS fee_type_name,
                -- From policies
                p.expiration_date,
                p.minimum_earned_percent,
                p.days_to_cancel,
                p.auditable_policy,
                p.has_filings,
                p.has_short_rate_terms,
                p.carrier_uid,
                p.line_of_business_uid,
                -- From carriers
                c.name AS carrier_name,
                -- From lines_of_business
                lob.name AS line_of_business_name,
                -- From intermediaries via policy_intermediaries
                i.name AS intermediary_name,
                ap.payment_amount AS down_payment
            FROM endorsements e
            LEFT JOIN endorsement_policies ep ON e.endorsement_uid = ep.endorsement_uid AND ep.deleted_at IS NULL
            LEFT JOIN endorsement_policy_fees epf ON ep.id = epf.endorsement_policy_id AND epf.deleted_at IS NULL
            LEFT JOIN fees f ON epf.fee_id = f.id AND f.deleted_at IS NULL
            LEFT JOIN fee_types ft ON f.fee_type_id = ft.id AND ft.deleted_at IS NULL
            -- Join with policies
            LEFT JOIN policies p ON ep.policy_uid = p.policy_uid AND p.deleted_at IS NULL
            -- Join with carriers
            LEFT JOIN carriers c ON p.carrier_uid = c.carrier_uid AND c.deleted_at IS NULL
            -- Join with line_of_business
            LEFT JOIN lines_of_business lob ON p.line_of_business_uid = lob.line_of_business_uid AND lob.deleted_at IS NULL
            -- Join with policy_intermediaries and intermediaries
            LEFT JOIN policy_intermediaries pi ON p.policy_uid = pi.policy_uid AND pi.deleted_at IS NULL
            LEFT JOIN application_payments ap ON e.endorsement_uid = ap.endorsement_uid AND ap.deleted_at IS NULL
            LEFT JOIN intermediaries i ON pi.intermediary_uid = i.intermediary_uid AND i.deleted_at IS NULL
            WHERE
                e.application_id = :application_id
                AND e.deleted_at IS NULL
        """

        result = self.db.execute(text(query), {"application_id": application_id})
        rows = result.mappings().fetchall()

        endorsements = []
        endorsement_map = {}

        for row in rows:
            uid = row.endorsement_uid
            if uid not in endorsement_map:
                endorsement = AdminEndorsementIdDTO(
                    endorsement_uid=uid,
                    policy_uid=row.policy_uid,
                    effective_date=row.effective_date,
                    premium=row.premium,
                    created_at=row.endorsement_created_at,
                    updated_at=row.endorsement_updated_at,
                    expiration_date=row.expiration_date,
                    minimum_earned_percent=row.minimum_earned_percent,
                    days_to_cancel=row.days_to_cancel,
                    auditable_policy=row.auditable_policy,
                    has_filings=row.has_filings,
                    has_short_rate_terms=row.has_short_rate_terms,
                    carrier_name=row.carrier_name,
                    line_of_business_name=row.line_of_business_name,
                    intermediary_name=row.intermediary_name,
                    fees=[],
                    down_payment=row.down_payment,
                )
                endorsement_map[uid] = endorsement
                endorsements.append(endorsement)

            if row.fee_amount is not None and row.fee_type_name is not None:
                fee_dto = AdminFeeDTO(
                    fee_type_name=row.fee_type_name,
                    fee_amount=row.fee_amount,
                )
                endorsement_map[uid].fees.append(fee_dto)

        return endorsements
    async def create_endorsement(
        self, application_id: int, endorsement: PolicyEndorsementDTO
    ):
        query: str = """
        SELECT application_uid, agency_uid
        FROM applications
        WHERE id = :application_id;
        """

        result = self.db.execute(
            text(query), {"application_id": application_id}
        ).first()
        application_uid, agency_uid = result

        final_payload = EndorsementRequestDTO(
            agencyUid=agency_uid,
            policies=[endorsement],
        )
        from app.services.application import ApplicationService
        portal_application = ApplicationService()
        body_data = portal_application.create_endorsement_body_data(
            final_payload, application_uid
        )
        # Make the POST request
        response = self.api.make_request(
            "POST", "/applications/" + application_uid + "/endorsement", body_data
        )

        if response.status_code == 200:
            return response.json()
        else:
            print(
                f"Failed to get data. Status code: {response.status_code}, Response: {response.text}"
            )
            raise PassthroughException(response.status_code, response.text)
        
    async def get_application_uid(self, application_uid: str):
        """
        Retrieve application details by application UID.

        This method delegates the operation to the repository layer to fetch 
        the application data associated with the provided UID.

        Args:
            application_uid (str): The unique identifier of the application.

        Returns:
            Any: The application details retrieved from the repository, typically as a dictionary or model instance.
        """
        return await self.repository.get_application_uid(application_uid)
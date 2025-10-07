from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.schemas.application import AdminPaymentIdDTO
from app.schemas.payment import AdminPaymentDTO
from app.services.admin.application import ApplicationService
from app.utils.pavo_api import PavoAPI
from app.repository.payments_repository import PaymentsRepository
import re



class PaymentService:
    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()
        self.repository = PaymentsRepository(db, self.api)

    async def get_payments(self, application_id: int) -> AdminPaymentIdDTO | None:
        query = """
            SELECT application_uid
            FROM applications
            WHERE id = :application_id;
        """
        result = self.db.execute(
            text(query), {"application_id": application_id}
        ).first()

        if not result:
            return None

        application_uid = result[0]
        response = self.api.make_request("GET", f"/payments/{application_uid}")

        application_service = ApplicationService(self.db)
        endorsements = application_service.get_endorsements_by_application_id(application_id)

        if response.status_code == 200:
            return AdminPaymentIdDTO(
                payment_data=response.json(),
                endorsements=endorsements
            )

        return None

    async def add_payment(self, application_id: int, payment_data: AdminPaymentDTO, user_id: int) -> bool:
        try:
            self._validate_payment_fields(payment_data)

            quote_query = text("""
                SELECT quote_uid
                FROM quotes
                WHERE application_id = :application_id AND status = 'accepted'
                LIMIT 1;
            """)
            quote_result = self.db.execute(
                quote_query, {"application_id": application_id}
            ).first()

            if not quote_result:
                return False

            quote_uid = quote_result[0]

        # Clean endorsement_uid (remove parentheses if any)
            endorsement_uid = payment_data.endorsement_uid
            if endorsement_uid:
                endorsement_uid = re.sub(r'\(.*?\)', '', endorsement_uid).strip()

                endorsement_quote_query = text("""
                    SELECT quote_uid
                    FROM quotes
                    WHERE endorsement_uid = :endorsement_uid AND status = 'accepted'
                    LIMIT 1;
                """)
                endorsement_result = self.db.execute(
                    endorsement_quote_query, {"endorsement_uid": endorsement_uid}
                ).first()

                if endorsement_result:
                    quote_uid = endorsement_result[0]

            else:
                endorsement_uid = None

            insert_query = text("""
                INSERT INTO application_payments (
                    application_id,
                    quote_uid,
                    payment_amount,
                    payment_type,
                    payment_status,            
                    created_at,
                    created_by,
                    payment_method,
                    fees,
                    endorsement_uid
                ) VALUES (
                    :application_id,
                    :quote_uid,
                    :payment_amount,
                    :payment_type,
                    :payment_status,
                    :created_at,
                    :created_by,
                    :payment_method,
                    :fees,
                    :endorsement_uid
                );
            """)
            payment_time = datetime.utcnow().strftime("%H:%M:%S")
            payment_datetime = payment_data.payment_date.replace(
                hour=int(payment_time[:2]),
                minute=int(payment_time[3:5]),
                second=int(payment_time[6:8])
            )

            self.db.execute(
                insert_query,
                {
                    "endorsement_uid": endorsement_uid,
                    "application_id": application_id,
                    "quote_uid": quote_uid,
                    "payment_amount": payment_data.payment_amount,
                    "payment_type": payment_data.payment_type,
                    "payment_status": payment_data.payment_status,
                    "created_at": payment_datetime,
                    "created_by": user_id,
                    "payment_method": payment_data.payment_method,
                    "fees": payment_data.payment_fee_amount,
                },
            )
            self.db.commit()
            return True
        except Exception as e:
            self.db.rollback()
            raise RuntimeError(
                f"Payment process failed for application_id={application_id}. Error: {e}"
            ) from e

    async def update_payment(self, payment_id: int, payment_data: AdminPaymentDTO, user_id: int) -> bool:
        try:
            self._validate_payment_fields(payment_data)

            query = text("""
                SELECT application_id, quote_uid, endorsement_uid 
                FROM application_payments 
                WHERE id = :payment_id AND deleted_at IS NULL;
            """)
            result = self.db.execute(query, {"payment_id": payment_id}).first()

            if not result:
                return False

            application_id = result[0]
            current_quote_uid = result[1]
            current_endorsement_uid = result[2]

            endorsement_uid = payment_data.endorsement_uid
            if endorsement_uid:
                endorsement_uid = re.sub(r'\(.*?\)', '', endorsement_uid).strip()

                endorsement_quote_query = text("""
                    SELECT quote_uid
                    FROM quotes
                    WHERE endorsement_uid = :endorsement_uid AND status = 'accepted'
                    LIMIT 1;
                """)
                endorsement_result = self.db.execute(
                    endorsement_quote_query, {"endorsement_uid": endorsement_uid}
                ).first()

                if endorsement_result:
                    current_quote_uid = endorsement_result[0]
            else:
                # Only override if there was a previous endorsement_uid
                if current_endorsement_uid:
                    endorsement_uid = None

                    quote_query = text("""
                        SELECT quote_uid
                        FROM quotes
                        WHERE application_id = :application_id AND status = 'accepted'
                        LIMIT 1;
                    """)
                    quote_result = self.db.execute(
                        quote_query, {"application_id": application_id}
                    ).first()

                    if quote_result:
                        current_quote_uid = quote_result[0]

            payment_time = datetime.utcnow().strftime("%H:%M:%S")
            payment_datetime = payment_data.payment_date.replace(
                hour=int(payment_time[:2]),
                minute=int(payment_time[3:5]),
                second=int(payment_time[6:8]),
            )

            update_query = text("""
                UPDATE application_payments
                SET 
                    payment_amount = :payment_amount,
                    payment_type = :payment_type,
                    payment_method = :payment_method,
                    fees = :fees,
                    created_at = :payment_date,
                    updated_at = :payment_date,
                    updated_by = :updated_by,
                    endorsement_uid = :endorsement_uid,
                    quote_uid = :quote_uid,
                    payment_status = :payment_status
                WHERE id = :payment_id;
            """)

            self.db.execute(
                update_query,
                {
                    "payment_id": payment_id,
                    "payment_amount": payment_data.payment_amount,
                    "payment_type": payment_data.payment_type,
                    "payment_method": payment_data.payment_method,
                    "created_at": payment_datetime,
                    "payment_date": payment_datetime,
                    "updated_by": user_id,
                    "endorsement_uid": endorsement_uid,
                    "quote_uid": current_quote_uid,
                    "payment_status": payment_data.payment_status,
                    "fees": payment_data.payment_fee_amount,
                },
            )
            self.db.commit()
            return True

        except Exception as e:
            self.db.rollback()
            raise RuntimeError(
                f"Update failed for payment_id={payment_id}. Error: {e}"
            ) from e


    async def delete_payment(self, payment_id: int) -> bool:
        try:
            query = """
                UPDATE application_payments
                SET deleted_at = :deleted_at
                WHERE id = :payment_id
            """
            self.db.execute(
                text(query),
                {
                    "payment_id": payment_id,
                    "deleted_at": datetime.utcnow(),
                },
            )
            self.db.commit()
            return True
        except Exception:
            self.db.rollback()
            return False

    def _validate_payment_fields(self, payment_data: AdminPaymentDTO):
        valid_payment_methods = {"cc", "ach", "check", "wire", "other"}
        valid_payment_types = {
            "down_payment",
            "recurring_scheduled",
            "monthly_payment",
            "late_payment",
        }

        if payment_data.payment_method not in valid_payment_methods:
            raise ValueError(f"Invalid payment_method: {payment_data.payment_method}")
        if payment_data.payment_type not in valid_payment_types:
            raise ValueError(f"Invalid payment_type: {payment_data.payment_type}")
        
    async def get_payments_uid(self, application_uid: str):
        """
        Retrieve payment records associated with a given application UID.

        This method delegates the retrieval logic to the underlying repository layer.

        Args:
            application_uid (str): The unique identifier of the application whose payments are being queried.

        Returns:
            Any: The result from the repository, typically a list or dictionary containing payment data.

        """
        return await self.repository.get_payments_uid(application_uid)    
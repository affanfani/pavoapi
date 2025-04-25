from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.utils.pavo_api import PavoAPI
from app.schemas.application import AdminPaymentIdDTO
from app.schemas.payment import AdminPaymentDTO



class PaymentService:
    def __init__(self, db: Session):
        self.db = db
        self.api = PavoAPI()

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

        if response.status_code == 200:
            return AdminPaymentIdDTO(payment_data=response.json())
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

            insert_query = text("""
                INSERT INTO application_payments (
                    application_id,
                    quote_uid,
                    payment_amount,
                    payment_type,
                    created_at,
                    created_by,
                    payment_method,
                    fees
                ) VALUES (
                    :application_id,
                    :quote_uid,
                    :payment_amount,
                    :payment_type,
                    :created_at,
                    :created_by,
                    :payment_method,
                    :fees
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
                    "application_id": application_id,
                    "quote_uid": quote_uid,
                    "payment_amount": payment_data.payment_amount,
                    "payment_type": payment_data.payment_type,
                    "created_at": payment_datetime,  # application_data.payment_date,
                    "created_by": user_id,
                    "payment_method": payment_data.payment_method,
                    "fees": 0.00,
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

            query = text(
                "SELECT id FROM application_payments WHERE id = :payment_id AND deleted_at IS NULL;"
            )
            result = self.db.execute(query, {"payment_id": payment_id}).first()

            if not result:
                return False

            update_query = text("""
                UPDATE application_payments
                SET 
                    payment_amount = :payment_amount,
                    payment_type = :payment_type,
                    payment_method = :payment_method,
                    updated_at = :payment_date,
                    updated_by = :updated_by
                WHERE id = :payment_id;
            """)

            payment_time = datetime.utcnow().strftime("%H:%M:%S")
            payment_datetime = payment_data.payment_date.replace(
                hour=int(payment_time[:2]),
                minute=int(payment_time[3:5]),
                second=int(payment_time[6:8]),
            )

            self.db.execute(
                update_query,
                {
                    "payment_id": payment_id,
                    "payment_amount": payment_data.payment_amount,
                    "payment_type": payment_data.payment_type,
                    "payment_method": payment_data.payment_method,
                    "payment_date": payment_datetime, # payment_data.payment_date,
                    "updated_by": user_id,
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
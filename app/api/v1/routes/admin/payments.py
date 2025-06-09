from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from types import SimpleNamespace
from app.db.database import session_scope_phoenix
from app.core.middleware.oauth import oauth_middleware
from app.schemas.payment import AdminPaymentDTO

from app.utils.exceptions import UnauthorizedException
from app.utils.roles import ADMIN

from app.services.admin.payments import PaymentService

router = APIRouter()


@router.get("/details/{application_uid}")
async def get_payments_uid(
    application_uid: str,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    """
    Retrieve payment details associated with a specific application UID.

    This endpoint is restricted to users with the 'ADMIN' role.
    It fetches payment information linked to the provided `application_uid`.

    Args:
        application_uid (str): The unique identifier of the application whose payments are being queried.
        db (Session): SQLAlchemy database session injected by dependency.
        session_data (SimpleNamespace): Session data from the OAuth middleware, containing user roles and metadata.

    Raises:
        UnauthorizedException: If the requesting user does not have the 'ADMIN' role.

    Returns:
        JSON response with the payment details as returned by PaymentService.get_payments_uid().
    """
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    paymentService = PaymentService(db)

    return await paymentService.get_payments_uid(application_uid)

@router.get("/{application_id}")
async def get_payments(
    application_id: int,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    paymentService = PaymentService(db)

    return await paymentService.get_payments(application_id)

@router.post("/{application_id}")
async def add_payment(
    application_id: int,
    payment_data: AdminPaymentDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    paymentService = PaymentService(db)
    user_id = session_data.user_id

    return await paymentService.add_payment(application_id, payment_data, user_id)

@router.patch("/{payment_id}")
async def update_payment(
    payment_id: int,
    payment_data: AdminPaymentDTO,
    db: Session = Depends(session_scope_phoenix),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    paymentService = PaymentService(db)
    user_id = session_data.user_id

    return await paymentService.update_payment(payment_id, payment_data, user_id)


@router.delete("/{payment_id}")
async def delete_payment(
    payment_id: int, 
    db: Session = Depends(session_scope_phoenix), 
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    roles = getattr(session_data, "roles", [])
    if ADMIN not in roles:
        raise UnauthorizedException(detail="Access denied. Admins only.")

    paymentService = PaymentService(db)

    return await paymentService.delete_payment(payment_id)
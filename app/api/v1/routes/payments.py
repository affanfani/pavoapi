from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body, Query
from app.core.middleware.oauth import oauth_middleware

from app.schemas.payment import PaymentRequestDTO
from app.services.payment import PaymentService
from app.db.database import session_scope
from sqlalchemy.orm import Session

router = APIRouter()

@router.post("")
async def create_payment(
    payment: PaymentRequestDTO,
):
    print(f"payment: {payment}")
    
    paymentService = PaymentService(payment.application_uid)

    response = await paymentService.make_payment(payment)

    return response.json()

@router.get("/{application_uid}")
async def get_payment_information(
    application_uid: str,
    db: Session = Depends(session_scope),
    custom_amount: float = Query(0),
):
    paymentService = PaymentService(application_uid)

    response = await paymentService.get_payment_information(custom_amount, db)
    
    return response
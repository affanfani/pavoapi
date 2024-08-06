from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body
from app.core.middleware.oauth import oauth_middleware

from app.schemas.payment import PaymentRequestDTO
from app.services.payment import PaymentService

router = APIRouter()

@router.post("")
async def create_payment(
    payment: PaymentRequestDTO,
):
    paymentService = PaymentService(payment.application_uid)

    response = await paymentService.make_payment(payment)

    return response

@router.get("/{application_uid}")
async def get_payment_information(
    application_uid: str,
):
    paymentService = PaymentService(application_uid)

    response = await paymentService.get_payment_information()

    return response

@router.get("/fees/{application_uid}/{amount}")
async def get_transaction_fees(
    application_uid: str,
    amount: float,
):
    paymentService = PaymentService(application_uid)

    response = await paymentService.get_transaction_fees(amount)

    return response
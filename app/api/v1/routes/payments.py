from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body
from app.core.middleware.oauth import oauth_middleware

from app.schemas.payment import PaymentRequestDTO
from app.services.payment import PaymentService

router = APIRouter()

@router.post("/")
async def create_payment(
    payment: PaymentRequestDTO,
):
    paymentService = PaymentService()

    response = await paymentService.make_down_payment(payment)

    return response

@router.get("/{application_uid}/")
async def get_payment_information(
    application_uid: str,
):
    paymentService = PaymentService()

    response = await paymentService.get_payment_information(application_uid)

    return response

@router.get("/fees/{amount}")
async def get_transaction_fees(
    amount: float,
):
    paymentService = PaymentService()

    response = await paymentService.get_transaction_fees(amount)

    return response
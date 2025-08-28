from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body, Query, Request
from app.core.middleware.oauth import oauth_middleware

from app.schemas.payment import PaymentRequestDTO, makePaymentRequestDTO, createPaymentResponseDTO, postPaymentRequestDTO  
from app.services.payment import PaymentService
from app.db.database import session_scope, session_scope_phoenix
from sqlalchemy.orm import Session
from app.core.log import logger


router = APIRouter()

@router.post("")
async def create_payment(
    payment: PaymentRequestDTO,
    request: Request,
    db: Session = Depends(session_scope),
    phoenix_db: Session = Depends(session_scope_phoenix),
):
    print(f"payment: {payment}")
    
    paymentService = PaymentService()

    response = await paymentService.make_payment(payment, request=request, db=db, phoenix_db=phoenix_db)

    return response.json()

@router.post("/create")
async def make_payment(
    payment: makePaymentRequestDTO,
    db: Session = Depends(session_scope),
) -> createPaymentResponseDTO:
    
    paymentService = PaymentService()

    response = await paymentService.make_payment_api(payment, db)
    
    return response

@router.get("/all/")
async def get_payments(
    agency_uid: str,
    db: Session = Depends(session_scope)
):
    paymentService = PaymentService()
    
    response = await paymentService.get_payments(agency_uid, db)
    
    return response

@router.post("/payment")
async def post_payment(
    payment: postPaymentRequestDTO,
    db: Session = Depends(session_scope)
):
    paymentService = PaymentService()
    
    response = await paymentService.post_payment(payment, db)
    
    return response

@router.get("/payment/{payment_uid}")
async def get_payment(
    payment_uid: str,
    db: Session = Depends(session_scope)
):
    paymentService = PaymentService()
    
    response = await paymentService.get_payment(payment_uid, db)
    
    return response

@router.get("/payment_history/{application_uid}")
async def get_payment_history(
    application_uid: str,
    db: Session = Depends(session_scope)
):
    paymentService = PaymentService(application_uid)

    response = await paymentService.get_payment_history(db)
    
    return response

@router.get("/{application_uid}")
async def get_payment_information(
    application_uid: str,
    db: Session = Depends(session_scope),
    custom_amount: float = Query(0),
):
    paymentService = PaymentService(application_uid)

    response = await paymentService.get_payment_information(custom_amount, db)
    logger.info("Retrieved payment information", extra={"application_uid": application_uid, "custom_amount": custom_amount, "response": response})
    
    return response
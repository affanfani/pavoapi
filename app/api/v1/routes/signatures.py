from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body, Request
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session

from app.schemas.signature import SignatureRequestDTO
from app.services.signature import SignatureService

from app.db.database import session_scope

router = APIRouter()

@router.post("")
async def add_signature(
    signature: SignatureRequestDTO,
    request: Request,
    db: Session = Depends(session_scope),
):
    signatureService = SignatureService(db)

    response = await signatureService.add_signature(signature, request)

    return response
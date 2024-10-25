import os
from types import SimpleNamespace

from fastapi import APIRouter, Depends, Body
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.middleware.oauth import oauth_middleware

from app.db.database import session_scope

from app.models.claims import Claim

from app.schemas.claims import ClaimRequestDTO
from app.services.claims.claim import ClaimService
from app.services.file import FileService
from app.utils.aws import generate_presigned_url, upload_file

router = APIRouter()


@router.post("")
async def create_claim(
    claim: ClaimRequestDTO,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    claimService = ClaimService(db)

    response = claimService.create(claim, session_data)

    return response

@router.get("")
async def list_claims(
    offset: int = 0,
    search: str = "",
    limit: int = 100,
    count: bool = False,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware),
):
    claimService = ClaimService(db)

    return claimService.list_claims(
       offset, limit, count, search, session_data
    )

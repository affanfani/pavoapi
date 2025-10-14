from types import SimpleNamespace
import os
import re

from fastapi import APIRouter, Depends, Body, Request, HTTPException
from app.core.middleware.oauth import oauth_middleware
from sqlalchemy.orm import Session

from app.schemas.signature import SignatureRequestDTO
from app.services.signature import SignatureService
from app.schemas.application import  UpdateStatusDTO
from app.services.application import ApplicationService
from app.utils.aws import generate_presigned_url
from app.models.signatures import Signature
from app.core.log import logger

from app.db.database import session_scope

router = APIRouter()

def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename to prevent path traversal and injection attacks.

    Args:
        filename: The filename to sanitize

    Returns:
        Sanitized filename

    Raises:
        HTTPException: If filename is invalid or potentially malicious
    """
    # Remove any path components
    filename = os.path.basename(filename)

    # Validate filename pattern for signatures
    # Expected format: signature_<KSUID>.<ext>
    if not re.match(r'^signature_[a-zA-Z0-9_\-]+\.(png|jpg|jpeg)$', filename, re.IGNORECASE):
        logger.warning(f"Invalid filename format rejected: {filename}")
        raise HTTPException(status_code=400, detail="Invalid filename format")

    # Prevent directory traversal sequences
    if '..' in filename or filename.startswith('.'):
        logger.warning(f"Path traversal attempt detected: {filename}")
        raise HTTPException(status_code=400, detail="Invalid filename")

    # Ensure reasonable filename length
    if len(filename) > 255:
        logger.warning(f"Filename too long rejected: {len(filename)} characters")
        raise HTTPException(status_code=400, detail="Filename too long")

    return filename

@router.post("")
async def add_signature(
    signature: SignatureRequestDTO,
    request: Request,
    db: Session = Depends(session_scope),
):
    signatureService = SignatureService(db)

    response = await signatureService.add_signature(signature, request)

    return response

@router.put("/updatestatus/")
async def update_application_status( request: UpdateStatusDTO, db: Session = Depends(session_scope)):
    application_service = ApplicationService(db)
    return await application_service.update_application_status(request.applicationUid, request.applicationStatus)

@router.get("/{filename}/url")
async def get_signature_presigned_url(
    filename: str,
    request: Request,
    db: Session = Depends(session_scope),
    session_data: SimpleNamespace = Depends(oauth_middleware)
):
    """
    Get a presigned URL for a signature file.

    **Security**: This endpoint requires authentication and verifies signature ownership.
    Users can only access presigned URLs for their own signatures.

    This endpoint uses tracking-aware URL generation to support both:
    - Organized paths (YYYY/MM/TYPE/entity_id/) tracked in Phoenix s3_uploads table
    - Legacy root-level paths for backward compatibility

    Args:
        filename: The signature filename (e.g., 'signature_xyz.png')
        session_data: Authenticated user session (injected by oauth_middleware)

    Returns:
        Dict with 'url' containing the presigned S3 URL

    Raises:
        HTTPException: 400 if filename is invalid, 404 if signature not found or unauthorized
    """
    # SECURITY FIX #1: Sanitize filename to prevent path traversal
    filename = sanitize_filename(filename)

    # SECURITY FIX #2: Verify user owns this signature (Authorization check)
    signature = db.query(Signature).filter(
        Signature.signature_file == filename,
        Signature.email == session_data.email,
        Signature.deleted_at.is_(None)  # Exclude deleted signatures
    ).first()

    if not signature:
        # SECURITY FIX #3: Generic error message to prevent enumeration
        # Return 404 for both "not found" and "unauthorized" cases
        logger.warning(
            f"Unauthorized signature access attempt: user={session_data.email}, "
            f"file={filename}, ip={request.client.host if request.client else 'unknown'}"
        )
        raise HTTPException(
            status_code=404,
            detail="Resource not found"
        )

    # SECURITY FIX #4: Generate presigned URL with reduced expiration (1 hour)
    presigned_url = await generate_presigned_url(filename, expiration=3600)

    if not presigned_url:
        # Generic error - don't reveal if file exists in S3
        logger.error(f"Failed to generate presigned URL: user={session_data.email}, file={filename}")
        raise HTTPException(
            status_code=404,
            detail="Resource not found"
        )

    # Audit log successful access
    logger.info(
        f"Presigned URL generated: user={session_data.email}, file={filename}, "
        f"app_uid={signature.application_uid}, ip={request.client.host if request.client else 'unknown'}"
    )

    return {
        "url": presigned_url,
        "filename": filename
    }
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.utils.pavo_api import PavoAPI
from app.db.database import session_scope

router = APIRouter(prefix="/applications", tags=["endorsements"])

@router.get("/{application_uid}/endorsements/{endorsement_uid}/pfa")
async def get_endorsement_pfa(
    application_uid: str,
    endorsement_uid: str,
    db: Session = Depends(session_scope)
):
    """
    Returns the PFA PDF file for a paid endorsement.
    """
    from urllib.parse import urlparse
    import boto3
    import os

    # Fetch application details from Pavo
    pavo_api = PavoAPI()
    response = pavo_api.make_request("GET", f"/applications/{application_uid}")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Failed to fetch application from Pavo")

    app_data = response.json()

    # Find the endorsement within the application
    endorsements = app_data.get("endorsements", [])
    endorsement = next((e for e in endorsements if e.get("uid") == endorsement_uid), None)
    if not endorsement:
        raise HTTPException(status_code=404, detail="Endorsement not found")

    # Find the quote for the endorsement
    quotes = endorsement.get("quotes", [])
    if not quotes:
        raise HTTPException(status_code=404, detail="No quotes found for this endorsement")

    # Assume only one relevant quote
    quote = quotes[0]

    # Construct S3 key from quote UID
    quote_uid = quote.get("uid")
    if not quote_uid:
        raise HTTPException(status_code=404, detail="Quote UID not found for this endorsement")

    from datetime import datetime

    current_date = datetime.now()
    s3_key = f"SIGNED_PFA/{current_date.year}/{current_date.month:02d}/{current_date.day:02d}/FinanceAgreement_{quote_uid}_signed.pdf"

    # Get bucket name from environment or config
    BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

    s3 = boto3.client('s3')
    try:
        s3_obj = s3.get_object(Bucket=BUCKET_NAME, Key=s3_key)
        file_stream = s3_obj['Body']
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"File not found in S3: {str(e)}")

    return StreamingResponse(
        file_stream,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="endorsement_pfa.pdf"'
        }
    )
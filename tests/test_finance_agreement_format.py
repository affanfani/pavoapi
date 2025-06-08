import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

from app.services.application import ApplicationService

@pytest.fixture
def application_service():
    return ApplicationService()

def test_generate_s3_key_new_format(application_service):
    quote_uid = "test_quote_123"
    with patch('app.services.application.datetime') as mock_datetime:
        mock_datetime.now.return_value = datetime(2025, 6, 15, tzinfo=timezone.utc)
        s3_key = application_service.generate_s3_key(quote_uid)
    
    expected_key = "SIGNED_PFA/2025/06/15/FinanceAgreement_test_quote_123_signed.pdf"
    assert s3_key == expected_key

def test_generate_s3_key_old_format(application_service):
    quote_uid = "test_quote_456"
    s3_key = application_service.generate_s3_key(quote_uid, use_old_format=True)
    
    expected_key = "FinanceAgreement_test_quote_456_signed.pdf"
    assert s3_key == expected_key

@pytest.mark.asyncio
async def test_get_application_new_format(application_service):
    application_uid = "test_app_789"
    quote_uid = "test_quote_789"
    
    # Mock database query
    application_service.db = MagicMock()
    application_service.db.query().filter().order_by().first.return_value = (quote_uid,)
    
    # Mock API request
    application_service.api = MagicMock()
    application_service.api.make_request.return_value.status_code = 200
    application_service.api.make_request.return_value.json.return_value = {
        "policies": [],
        "quotes": [],
        "insured": {"name": "Test Insured", "addresses": {"business": {}}}
    }
    
    # Mock generate_presigned_url
    with patch('app.services.application.generate_presigned_url') as mock_generate_url:
        mock_generate_url.side_effect = [
            "https://example.com/new_format.pdf",  # New format URL
            None  # Old format URL (not used in this case)
        ]
        
        result = await application_service.get_application(application_uid)
    
    assert result["pfa_signed"] == "https://example.com/new_format.pdf"
    assert mock_generate_url.call_count == 1  # Only called once for the new format

@pytest.mark.asyncio
async def test_get_application_old_format(application_service):
    application_uid = "test_app_012"
    quote_uid = "test_quote_012"
    
    # Mock database query
    application_service.db = MagicMock()
    application_service.db.query().filter().order_by().first.return_value = (quote_uid,)
    
    # Mock API request
    application_service.api = MagicMock()
    application_service.api.make_request.return_value.status_code = 200
    application_service.api.make_request.return_value.json.return_value = {
        "policies": [],
        "quotes": [],
        "insured": {"name": "Test Insured", "addresses": {"business": {}}}
    }
    
    # Mock generate_presigned_url
    with patch('app.services.application.generate_presigned_url') as mock_generate_url:
        mock_generate_url.side_effect = [
            None,  # New format URL (not found)
            "https://example.com/old_format.pdf"  # Old format URL
        ]
        
        result = await application_service.get_application(application_uid)
    
    assert result["pfa_signed"] == "https://example.com/old_format.pdf"
    assert mock_generate_url.call_count == 2  # Called twice, once for new format and once for old format
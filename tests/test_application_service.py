"""
This module contains unit tests for the ApplicationService class.

It covers the following main functionalities:
1. Uploading files to S3
2. Generating presigned URLs for S3 objects
3. Submitting application files
4. Error handling for file uploads and API requests

The tests use mocking to isolate the ApplicationService from external dependencies
such as the S3 service and the Pavo API.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
import sys
import os
from fastapi import UploadFile
from io import BytesIO

# Add the project root directory to the Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app.services.application import ApplicationService
from app.utils.exceptions import InternalException, PassthroughException
from app.utils.pavo_api import PavoAPI

@pytest.fixture
def application_service():
    return ApplicationService()

@pytest.mark.asyncio
async def test_upload_to_s3(application_service):
    with patch('app.services.application.upload_to_s3') as mock_upload, \
         patch.object(PavoAPI, 'make_request') as mock_make_request:
        mock_file = UploadFile(filename="test_file.pdf", file=BytesIO(b"test content"))
        mock_upload.return_value = {"fileName": "test_file.pdf"}
        mock_make_request.return_value = MagicMock(status_code=200, json=lambda: {"success": True})
        
        result = await application_service.submit_application_file("app123", "document", mock_file)
        
        mock_upload.assert_called_once_with(mock_file)
        assert result == {"success": True}

@pytest.mark.asyncio
async def test_get_application_file_url(application_service):
    with patch('app.services.application.generate_presigned_url') as mock_generate_url:
        mock_generate_url.return_value = "https://example.com/presigned_url"
        
        result = await application_service.get_application_file_url("test_file.pdf")
        
        mock_generate_url.assert_called_once_with("test_file.pdf")
        assert result == "https://example.com/presigned_url"

@pytest.mark.asyncio
async def test_get_application_file_url_error(application_service):
    with patch('app.services.application.generate_presigned_url') as mock_generate_url:
        mock_generate_url.side_effect = Exception("Failed to generate URL")
        
        with pytest.raises(InternalException):
            await application_service.get_application_file_url("test_file.pdf")

@pytest.mark.asyncio
async def test_submit_application_file(application_service):
    with patch('app.services.application.upload_to_s3') as mock_upload, \
         patch.object(PavoAPI, 'make_request') as mock_make_request:
        mock_file = UploadFile(filename="test_file.pdf", file=BytesIO(b"test content"))
        mock_upload.return_value = {"fileName": "test_file.pdf"}
        mock_make_request.return_value = MagicMock(status_code=200, json=lambda: {"success": True})
        
        result = await application_service.submit_application_file("app123", "document", mock_file)
        
        mock_upload.assert_called_once_with(mock_file)
        mock_make_request.assert_called_once()
        assert result == {"success": True}

@pytest.mark.asyncio
async def test_submit_application_file_upload_error(application_service):
    with patch('app.services.application.upload_to_s3') as mock_upload:
        mock_file = UploadFile(filename="test_file.pdf", file=BytesIO(b"test content"))
        mock_upload.side_effect = Exception("Upload failed")
        
        with pytest.raises(InternalException):
            await application_service.submit_application_file("app123", "document", mock_file)

@pytest.mark.asyncio
async def test_submit_application_file_api_error(application_service):
    with patch('app.services.application.upload_to_s3') as mock_upload, \
         patch.object(PavoAPI, 'make_request') as mock_make_request:
        mock_file = UploadFile(filename="test_file.pdf", file=BytesIO(b"test content"))
        mock_upload.return_value = {"fileName": "test_file.pdf"}
        mock_make_request.return_value = MagicMock(status_code=500, text="Internal Server Error")
        
        with pytest.raises(PassthroughException):
            await application_service.submit_application_file("app123", "document", mock_file)
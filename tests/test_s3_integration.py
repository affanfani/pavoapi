"""
This module contains integration tests for S3 operations and the ApplicationService.

The test suite covers:
1. Uploading files to S3
2. Generating presigned URLs for S3 objects
3. Listing S3 bucket contents
4. ApplicationService file upload functionality

These tests interact with a real S3 bucket (specified by AWS_S3_BUCKET environment variable)
to verify the correct operation of S3-related functions. The ApplicationService test uses
mocking to isolate the service from external dependencies.

Note: These tests require valid AWS credentials and permissions to access the specified S3 bucket.
"""

import os
import sys
import pytest
import boto3
from fastapi import UploadFile
from io import BytesIO
import logging
from unittest.mock import patch, MagicMock

# Add the project root to the Python path
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, project_root)

from app.services.application import ApplicationService
from app.utils.aws import upload_to_s3, generate_presigned_url

# Use environment variables for AWS region and bucket name
AWS_REGION = os.environ.get('AWS_REGION', 'us-east-1')
BUCKET_NAME = os.environ.get('AWS_S3_BUCKET', 'dev-pavo-documents-upload')

if not BUCKET_NAME:
    pytest.skip("AWS S3 bucket name not set in environment variables", allow_module_level=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@pytest.fixture(scope='module')
def s3_resource():
    return boto3.resource('s3', region_name=AWS_REGION)

@pytest.mark.asyncio
async def test_upload_to_s3(s3_resource):
    logger.info(f"Starting test_upload_to_s3 with bucket: {BUCKET_NAME}")
    # Create a test file
    file_content = b"test content"
    file = UploadFile(filename="test.txt", file=BytesIO(file_content))

    try:
        # Upload the file
        result = await upload_to_s3(file)
        logger.info(f"Upload result: {result}")

        assert "fileName" in result, f"fileName not in result: {result}"
        file_name = result["fileName"]

        # Verify the file was uploaded
        obj = s3_resource.Object(BUCKET_NAME, file_name)
        content = obj.get()['Body'].read()
        assert content == file_content, f"File content mismatch. Expected: {file_content}, Got: {content}"
        logger.info(f"File content verified: {content}")

        # Clean up
        obj.delete()
        logger.info("File deleted")
    except Exception as e:
        logger.error(f"Error in test_upload_to_s3: {str(e)}")
        raise

@pytest.mark.asyncio
async def test_generate_presigned_url(s3_resource):
    logger.info(f"Starting test_generate_presigned_url with bucket: {BUCKET_NAME}")
    test_key = "test_presigned_url.txt"
    
    try:
        # Upload a file first
        s3_resource.Object(BUCKET_NAME, test_key).put(Body=b"test content")
        logger.info(f"Test file uploaded with key: {test_key}")

        # Generate a presigned URL
        url = await generate_presigned_url(test_key)
        logger.info(f"Generated presigned URL: {url}")

        assert url is not None, "Presigned URL is None"
        assert url.startswith("https://"), f"URL does not start with https://: {url}"
        assert BUCKET_NAME in url, f"Bucket name not in URL: {url}"
        assert test_key in url, f"Test key not in URL: {url}"

        # Clean up
        s3_resource.Object(BUCKET_NAME, test_key).delete()
        logger.info("Test file deleted")
    except Exception as e:
        logger.error(f"Error in test_generate_presigned_url: {str(e)}")
        raise

# Add this function to check S3 bucket contents
@pytest.mark.asyncio
async def test_list_bucket_contents(s3_resource):
    logger.info(f"Listing contents of bucket: {BUCKET_NAME}")
    bucket = s3_resource.Bucket(BUCKET_NAME)
    for obj in bucket.objects.all():
        logger.info(f"Object: {obj.key}")

@pytest.mark.asyncio
async def test_application_service_file_upload():
    logger.info(f"Starting test_application_service_file_upload with bucket: {BUCKET_NAME}")
    application_service = ApplicationService()
    file_content = b"test application file"
    file = UploadFile(filename="application.txt", file=BytesIO(file_content))

    # Mock the API request
    with patch.object(application_service, 'api') as mock_api, \
         patch('app.services.application.upload_to_s3') as mock_upload_to_s3, \
         patch('app.services.application.generate_presigned_url') as mock_generate_presigned_url:
        
        mock_upload_to_s3.return_value = {"fileName": "mocked_file_key"}
        mock_generate_presigned_url.return_value = "https://mocked-presigned-url.com"
        
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"file_key": "mocked_file_key", "url": "https://mocked-url.com"}
        mock_api.make_request.return_value = mock_response

        result = await application_service.submit_application_file("app123", "document", file)
        logger.info(f"Application service result: {result}")

    assert "file_key" in result, f"file_key not in result: {result}"
    assert "url" in result, f"url not in result: {result}"

    logger.info("Application service file upload test completed")

if __name__ == "__main__":
    pytest.main([__file__])

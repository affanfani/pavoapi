import pytest
from helpers import AsyncAPIClient
from unittest.mock import patch, MagicMock
from dotenv import load_dotenv
import os

load_dotenv()

api_client = AsyncAPIClient()

@pytest.mark.asyncio
async def test_authenticate_success():
    login_request_data = {
        "email": os.environ.get("TEST_EMAIL"),
        "referral": None
    } 

    status_code, response = await api_client.execute(
        api_client.post,
        "/auth/login",
        data=login_request_data
    )
    assert status_code == 200

@pytest.mark.asyncio
async def test_authenticate_failure_invalid_email():
    invalid_login_request_data = {
        "email": "invalid_email@example",
        "referral": None
    } 
    
    status_code, response = await api_client.execute(
        api_client.post,
        "/auth/login",
        data=invalid_login_request_data
    )
    
    response = response.json()
    assert status_code == 422
    assert "Invalid email address" in response['detail'][0]['msg']

@pytest.mark.asyncio
async def test_authenticate_failure_missing_email():
    status_code, response = await api_client.execute(
        api_client.post,
        "/auth/login"
    )
    
    response = response.json()
    assert status_code == 422
    assert response['detail'][0]['msg'] == 'Field required'

@pytest.mark.asyncio
async def test_gettoken_failure_missing_data():
    status_code, response = await api_client.execute(
        api_client.post,
        "/auth/gettoken"
    )
    
    response = response.json()
    assert status_code == 422
    assert response['detail'][0]['msg'] == "Field required"


@pytest.fixture
def mock_stytch_client():
    with patch('stytch.Client') as mock_client:
        yield mock_client

@pytest.mark.asyncio
async def test_gettoken_success(mock_stytch_client):
    mock_response = MagicMock()
    mock_response.session_token = 'mocked_session_token'
    
    mock_stytch_client.return_value.oauth.authenticate.return_value = mock_response

    token_request = {"token": "valid_oauth_token", "tokenType": "oauth"}
    
    status, response = await api_client.execute(
        api_client.post,
        "/auth/gettoken", 
        data=token_request
        )

    assert status == 200
    assert response.json() == {"sessionToken": "mocked_session_token"}

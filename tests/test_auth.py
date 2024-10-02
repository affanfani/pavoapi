import pytest
from helpers import AsyncAPIClient
from app.schemas.auth import LoginRequestDTO
from dotenv import load_dotenv
import os

load_dotenv()

@pytest.mark.anyio
async def test_authenticate():
    api_client = AsyncAPIClient()
    login_request = LoginRequestDTO(email=os.environ.get("TEST_EMAIL"), referral=None)

    status_code, response = await api_client.execute(
        api_client.post,
        "/auth/login",
        data=login_request.dict()
    )
    print(response)
    assert status_code == 200  

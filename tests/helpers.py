from httpx import AsyncClient
from httpx import ASGITransport
from main import app 
from dotenv import load_dotenv
import os

load_dotenv()

class AsyncAPIClient:
    def __init__(self):
        self.app = app
        self.base_url = os.environ.get("TEST_BASE_URL")

    async def __aenter__(self):
        self.client = AsyncClient(transport=ASGITransport(app=self.app), base_url=self.base_url)
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        await self.client.aclose()

    async def get(self, endpoint, **kwargs):
        response = await self.client.get(endpoint, **kwargs)
        return response.status_code, response.json()

    async def post(self, endpoint, data=None, **kwargs):
        response = await self.client.post(endpoint, json=data, **kwargs)
        return response.status_code, response
    
    async def put(self, endpoint, data=None, **kwargs):
        response = await self.client.put(endpoint, json=data, **kwargs)
        return response.status_code, response.json()

    async def delete(self, endpoint, **kwargs):
        response = await self.client.delete(endpoint, **kwargs)
        return response.status_code, response.json()

    async def patch(self, endpoint, data=None, **kwargs):
        response = await self.client.patch(endpoint, json=data, **kwargs)
        return response.status_code, response.json()

    async def execute(self, method, endpoint, **kwargs):
        async with self:
            return await method(endpoint, **kwargs)


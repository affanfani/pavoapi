import logging
from dotenv import load_dotenv
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from app.api.api import router_v1_public, router_v1_secured, router_v2_secured

load_dotenv()

logging.basicConfig(level=logging.INFO)

# Get environment variable
ENV = os.environ.get('ENV', 'dev')

# Only set root_path for AWS deployments (staging/prod)
# Local development doesn't need root_path
if ENV in ['staging', 'prod']:
    app = FastAPI(
        title="Portal API",
        root_path=f"/{ENV}/",
        openapi_url="/openapi.json",  # Explicitly set OpenAPI endpoint
        docs_url="/docs",              # Swagger UI endpoint
        redoc_url="/redoc",           # ReDoc endpoint
    )
else:
    # Local development - no root_path
    app = FastAPI(
        title="Portal API",
        openapi_url="/openapi.json",  # Explicitly set OpenAPI endpoint
        docs_url="/docs",              # Swagger UI endpoint
        redoc_url="/redoc",           # ReDoc endpoint
    )

origins = [
    "*",
    os.environ.get("PORTAL_URL"),  # The frontend's origin
    os.environ.get("ADMIN_DASHBOARD_URL")
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.info("FastAPI app created")

logging.info("environment variables loaded successfully")
print(f"[DEBUG] dump ENV: {ENV}")

app.include_router(router_v1_public, prefix="/api/v1")
app.include_router(router_v1_secured, prefix="/api/v1")
app.include_router(router_v2_secured, prefix="/api/v2")

logging.info("FastAPI app started")

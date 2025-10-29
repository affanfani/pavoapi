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

origins = [
    "*",
    os.environ.get("PORTAL_URL"),  # The frontend's origin
    os.environ.get("ADMIN_DASHBOARD_URL")
]

# Production configuration: docs at root, API at /prod
# This maintains backward compatibility while enabling root-level docs access
if ENV in ['staging', 'prod']:
    # Create single app with docs at root
    app = FastAPI(
        title="Portal API",
        openapi_url="/openapi.json",  # OpenAPI spec at root
        docs_url="/docs",              # Swagger UI at root
        redoc_url="/redoc",           # ReDoc at root
    )

    # Add routers with /{ENV}/ prefix (e.g., /prod/)
    # This preserves all existing API endpoints at /prod/api/v1/...
    app.include_router(router_v1_public, prefix=f"/{ENV}/api/v1")
    app.include_router(router_v1_secured, prefix=f"/{ENV}/api/v1")
    app.include_router(router_v2_secured, prefix=f"/{ENV}/api/v2")

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    logging.info(f"FastAPI app created: docs at root, API at /{ENV}/")
else:
    # Local development - simple single app
    app = FastAPI(
        title="Portal API",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Add routers directly to app
    app.include_router(router_v1_public, prefix="/api/v1")
    app.include_router(router_v1_secured, prefix="/api/v1")
    app.include_router(router_v2_secured, prefix="/api/v2")

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    logging.info("FastAPI app created for local development")

logging.info("environment variables loaded successfully")
print(f"[DEBUG] dump ENV: {ENV}")

logging.info("FastAPI app started")

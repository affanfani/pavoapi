import logging
from dotenv import load_dotenv
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware


from app.api.api import router_v1_public, router_v1_secured, router_v2_secured

load_dotenv()

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Portal API",
    root_path=f"/{os.environ.get("ENV")}/",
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

### this is for local development only
# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=[
#         "http://localhost:5173",
#         "http://127.0.0.1:5173",
#     ],
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )

logging.info("FastAPI app created")

logging.info("environment variables loaded successfully")
print(f"[DEBUG] dump ENV: {os.environ.get('ENV')}")

app.include_router(router_v1_public, prefix="/api/v1")
app.include_router(router_v1_secured, prefix="/api/v1")
app.include_router(router_v2_secured, prefix="/api/v2")

logging.info("FastAPI app started")

import logging
from dotenv import load_dotenv
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from mangum import Mangum

from app.api.api import router_v1_public, router_v1_secured
from app.utils import params
from app.utils.db_conn_test import DBConnectionTester

from mangum import Mangum

load_dotenv()

logging.basicConfig(level=logging.INFO)

app = FastAPI(
    title="Portal API",
    root_path=f"/{os.environ.get("ENV")}/",
)

origins = [
    "*",
    os.environ.get("PORTAL_URL"),  # The frontend's origin
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

logging.info("FastAPI app created")

# logging.info("Start loading environment variables from AWS SSM")
# env_manager = params.ParameterHelper()
# logging.info(f"{env_manager}")
# env_manager.load_env_variables()
# env_manager.update_environment_variables()
# env_manager.log_environment_variables()
logging.info("Testing DB connection")
tester = DBConnectionTester()
tester.test_connection()
logging.info("environment variables loaded successfully")
print(f"[DEBUG] dump ENV: {os.environ.get('ENV')}")

app.include_router(router_v1_public, prefix="/api/v1")
app.include_router(router_v1_secured, prefix="/api/v1")

handler = Mangum(app)
logging.info("FastAPI app started")

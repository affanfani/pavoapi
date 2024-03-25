import logging
from fastapi import FastAPI
from mangum import Mangum

from app.api.api import router_v1_public, router_v1_secured

from mangum import Mangum

logging.basicConfig(level=logging.INFO)

app = FastAPI(openapi_prefix="/dev/")

logging.info("FastAPI app created")

logging.basicConfig(level=logging.INFO)

app.include_router(router_v1_public, prefix="/api/v1")
app.include_router(router_v1_secured, prefix="/api/v1")

handler = Mangum(app)
logging.info("FastAPI app started")
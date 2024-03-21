from fastapi import APIRouter, Depends

from .v1.routes import (
    auth,
)

# Below routes are publicly accessible witout OAuth Bearer Token authentication
# =============================================================================
router_v1_public = APIRouter()
router_v1_public.include_router(auth.router, prefix="/auth", tags=["authorization"])
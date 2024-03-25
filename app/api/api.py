from fastapi import APIRouter, Depends

from app.core.middleware.oauth import OAuthMiddleware

from .v1.routes import (
    auth,
    agency,
    application,
    session,
)

oauth_middleware = OAuthMiddleware()
def is_authenticated(authenticated: dict = Depends(oauth_middleware)):
    return authenticated

# Below routes are all protected by OAuth2 Bearer token
# =============================================================================
router_v1_secured = APIRouter(dependencies=[Depends(is_authenticated)])
router_v1_secured.include_router(session.router, prefix="/session", tags=["session"])
router_v1_secured.include_router(agency.router, prefix="/agency", tags=["agency"])
router_v1_secured.include_router(application.router, prefix="/application", tags=["agency"])

# Below routes are publicly accessible witout OAuth Bearer Token authentication
# =============================================================================
router_v1_public = APIRouter()
router_v1_public.include_router(auth.router, prefix="/auth", tags=["authorization"])
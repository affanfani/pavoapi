from fastapi import APIRouter, Depends

from app.core.middleware.oauth import OAuthMiddleware

from .v1.routes import (
    agencies,
    auth,
    applications,
    files,
    payments,
    session,
    signatures,
    intermediary,
    carrier,
    ledger,
    line_of_business,
    unsubscribe_mail,
    endorsements,
    notifications,
    signed_agreement_file_analysis, 
)

from app.api.v1.routes.public_files import router as public_files_router


from .v1.routes.admin import( 
    auth as admin_auth,
    session as admin_session, 
    agencies as admin_agencies,
    applications as admin_applications,
    intermediary as admin_intermediary,
    carriers as admin_carriers,
    line_of_business as admin_line_of_business,
    policy as admin_policy,
    payments as admin_payments,
    quotes as admin_quote,
    users as admin_users,
)


from .v2.routes.admin import( 
    applications as admin_applications_v2,
    application_file as admin_applications_file_v2,
    s3_uploads as admin_s3_uploads_v2,
    provider_agencies as admin_provider_agencies,
    provider_blacklists as admin_provider_blacklists,
)

from .v1.routes.claims import( 
    auth as claims_auth,
    claims,
    session as claims_session
)


oauth_middleware = OAuthMiddleware()
def is_authenticated(authenticated: dict = Depends(oauth_middleware)):
    return authenticated

# Below routes are all protected by OAuth2 Bearer token
# =============================================================================
router_v1_secured = APIRouter(dependencies=[Depends(is_authenticated)])
router_v1_secured.include_router(agencies.router, prefix="/agencies", tags=["agencies"])
router_v1_secured.include_router(applications.router, prefix="/applications", tags=["applications"])
router_v1_secured.include_router(session.router, prefix="/session", tags=["session"])
router_v1_secured.include_router(intermediary.router, prefix="/intermediary", tags=["intermediary"])
router_v1_secured.include_router(carrier.router, prefix="/carrier", tags=["carrier"])
router_v1_secured.include_router(ledger.router,prefix="/ledger",tags=["ledger"]) 
router_v1_secured.include_router(line_of_business.router,prefix="/lob",tags=["lob"]) 

#router_v1_secured.include_router(files.router, prefix="/files", tags=["files"])
#router_v1_secured.include_router(signatures.router, prefix="/signatures", tags=["signatures"])
router_v1_secured.include_router(endorsements.router, prefix="/endorsements", tags=["endorsements"])
router_v1_secured.include_router(notifications.router, prefix="/notifications", tags=["notifications"])

# Below routes are publicly accessible without OAuth Bearer Token authentication
# =============================================================================
router_v1_public = APIRouter()
router_v1_public.include_router(auth.router, prefix="/auth", tags=["authorization"])
router_v1_public.include_router(payments.router, prefix="/payments", tags=["payments"])
router_v1_public.include_router(files.router, prefix="/files", tags=["files"])
router_v1_public.include_router(signatures.router, prefix="/signatures", tags=["signatures"])
router_v1_public.include_router(unsubscribe_mail.router, prefix="/unsubscribe", tags=["unsubscribe"])
router_v1_public.include_router(public_files_router, prefix="/public-files", tags=["public-files"])
router_v1_public.include_router(signed_agreement_file_analysis.router, prefix="/signed-agreement-file-analysis", tags=["signed-agreement-file-analysis"])

# Admin Routes
# =============================================================================
router_v1_public.include_router(admin_auth.router, prefix="/admin", tags=["admin", "auth"])
router_v1_secured.include_router(admin_session.router, prefix="/admin/session", tags=["session", "admin"])
router_v1_secured.include_router(admin_agencies.router, prefix="/admin/agencies", tags=["agencies", "admin"])
router_v1_secured.include_router(admin_applications.router, prefix="/admin/applications", tags=["applications", "admin"])
router_v1_secured.include_router(admin_payments.router, prefix="/admin/payments", tags=["payments", "admin"])
router_v1_secured.include_router(admin_intermediary.router, prefix="/admin/intermediaries", tags=["intermediaries", "admin"])
router_v1_secured.include_router(admin_carriers.router, prefix="/admin/carriers", tags=["carriers", "admin"])
router_v1_secured.include_router(admin_line_of_business.router, prefix="/admin/lob", tags=["lob", "admin"])
router_v1_secured.include_router(admin_policy.router, prefix="/admin/policy", tags=["policy", "admin"])
router_v1_secured.include_router(admin_quote.router, prefix="/admin/quote", tags=["quote", "admin"])
router_v1_secured.include_router(admin_users.router, prefix="/admin/users", tags=["users", "admin"])

# Claim Routes
# =============================================================================
router_v1_public.include_router(claims_auth.router, prefix="/claims", tags=["auth"])
router_v1_secured.include_router(claims.router, prefix="/claims/claims", tags=["claims"])
router_v1_secured.include_router(claims_session.router, prefix="/claims/session", tags=["session"])





router_v2_secured = APIRouter( dependencies=[Depends(is_authenticated)])

# Admin Routes V2
# =============================================================================
router_v2_secured.include_router(admin_applications_v2.router, prefix="/admin/applications", tags=["applications", "admin", "v2"])
router_v2_secured.include_router(admin_applications_file_v2.router, prefix="/admin/application-files", tags=["application-files", "admin", "v2"])
router_v2_secured.include_router(admin_s3_uploads_v2.router, prefix="/admin/s3-uploads", tags=["s3-uploads", "admin", "v2"])
router_v2_secured.include_router(admin_provider_agencies.router, prefix="/admin/provider-agencies", tags=["provider-agencies", "admin", "v2"])
router_v2_secured.include_router(admin_provider_blacklists.router, prefix="/admin/provider-blacklists", tags=["provider-blacklists", "admin", "v2"])
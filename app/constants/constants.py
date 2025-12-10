import os

ROLE_ADMIN = "ADMIN"
ROLE_AGENCY_ADMIN = "AGENCY_ADMIN"
ROLE_AGENCY_MEMBER = "AGENCY_MEMBER"
NO_ROLE = "NOT_USER"

LOGGER_INFO_GENERATE_NEW_CUOTE = "Generating new quote"
LOGGER_INFO_UPDATE_APPLICATION_SERVICE = "Service: Update application"
TYPE_PFA_FILE = "PFA"
TYPE_SIGNED_PFA_FILE = "Signed PFA"
TYPE_SIGNED_PFA_2_FILE = "SIGNED_PFA"

LOGGER_INFO_UPDATE_APPLICATION_FILE = "Updating application file"
LOGGER_INFO_DELETE_APPLICATION_FILE = "Deleting application file"
LOGGER_INFO_UPDATE_APPLICATION_FILE_SERVICE = "Service: Update application file"
LOGGER_INFO_DELETE_APPLICATION_FILE_SERVICE = "Service: Delete application file"
LOGGER_INFO_ADMIN_UPDATE_QUOTE_SERVICE = "Service: Update quote"
LOGGER_INFO_ADMIN_UPDATE_AGENCY_SERVICE = "Service: Update agency details"
LOGGER_INFO_ADMIN_UPDATE_AGENCY = "Update agency details"
LOGGER_INFO_ADMIN_CREATE_USER_SERVICE = "Service: Create user"
LOGGER_INFO_ADMIN_UPDATE_USER_SERVICE = "Service: Update user by id"
LOGGER_INFO_ADMIN_CREATE_PROVIDER_AGENCY_SERVICE = "Service: create_provider_agency"
LOGGER_INFO_ADMIN_UPDATE_PROVIDER_AGENCY_SERVICE = (
    "Service: update_provider_agency_by_id"
)
LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST_SERVICE = (
    "Service: create_provider_blacklist"
)
LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST_SERVICE = (
    "Service: update_provider_blacklists_by_id"
)
LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST_SERVICE = (
    "Service: delete_provider_blacklist_by_provider_uid"
)

LOGGER_INFO_ADMIN_CREATE_PROVIDER_AGENCY = "create_provider_agency"
LOGGER_INFO_ADMIN_UPDATE_PROVIDER_AGENCY = "update_provider_agency_by_id"
LOGGER_INFO_ADMIN_CREATE_PROVIDER_BLACKLIST = "create_provider_blacklist"
LOGGER_INFO_ADMIN_UPDATE_PROVIDER_BLACKLIST = "update_provider_blacklists_by_id"
LOGGER_INFO_ADMIN_DELETE_PROVIDER_BLACKLIST = (
    "delete_provider_blacklist_by_provider_uid"
)

LOGGER_INFO_ADMIN_CREATE_USER = "Create user full"
LOGGER_INFO_ADMIN_UPDATE_USER = "Update user full"

MESSAGE_CREATE_USER = "User created successfully"
MESSAGE_UPDATE_USER = "User updated successfully"

# S3 bucket for temporary storage of PFA  files pending analysis
# Production should override this via PFA_ANALYSIS_TEMP_STORAGE_BUCKET environment variable
TEMP_BUCKET_NAME = os.environ.get(
    "PFA_ANALYSIS_TEMP_STORAGE_BUCKET", "dev-signed-agreements-temp-storage"
)

# File upload validation
MAX_UPLOAD_FILE_SIZE_MB = 50
ALLOWED_MIME_TYPES = ["application/pdf"]

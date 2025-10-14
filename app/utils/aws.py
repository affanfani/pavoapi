import boto3
import os
import re
import asyncio
from datetime import datetime, timezone
from dateutil.relativedelta import relativedelta
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs
from app.core.log import logger
from fastapi import File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from botocore.exceptions import ClientError
from urllib.parse import unquote

load_dotenv()


s3 = boto3.client('s3', region_name=os.environ.get("AWS_REGION", "us-east-1"))

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")
LOCAL_FILE_PATH = os.environ.get("LOCAL_FILE_PATH", "/tmp/")

logger.info(f"BUCKET_NAME: {BUCKET_NAME}")
logger.info(f"LOCAL_FILE_PATH: {LOCAL_FILE_PATH}")

async def upload_to_s3(file: UploadFile = File(...), entity_type: str = None, entity_id: str = None, file_type: str = None):
    file_name = file.filename
    contents = await file.read()

    extension = file_name.split('.')[-1]
    file_name_array = file_name.split('.')[:-1]
    base_file_name = '.'.join(file_name_array)
    file_key = KsuidMs()
 
    if base_file_name.startswith("signature"):
        final_file_name = base_file_name+"_"+str(file_key)+"."+extension
    else:
        final_file_name = base_file_name+"."+extension
    
    # Always use organized S3 paths
    # Default to 'document' file type if not specified
    s3_file_type = file_type or 'document'
    # Use generate_s3_key for all uploads to ensure organization
    put_key = generate_s3_key(s3_file_type, final_file_name, entity_id)
    
    file_obj = BytesIO(contents)
    try:
        s3.upload_fileobj(
            Fileobj=file_obj,
            Bucket=BUCKET_NAME,
            Key=put_key
        )
        logger.info(f"Successfully uploaded {put_key} to {BUCKET_NAME}")
        
        # Selective S3 upload tracking in Phoenix
        if os.environ.get("ENABLE_PHOENIX_FILE_REGISTRATION", "false").lower() == "true":
            try:
                from app.services.file_registration import get_file_registration_service
                reg_service = get_file_registration_service()
                
                # Determine if this file should be tracked in s3_uploads
                # Regular documents with entity_id will go through existing application_files flow
                if reg_service.should_track_in_s3_uploads(
                    file_type=file_type or ("signature" if base_file_name.startswith("signature") else "document"),
                    entity_id=entity_id,
                    filename=final_file_name
                ):
                    # Track in s3_uploads table (signatures, signed PFAs, files without entity)
                    reg_service.track_upload(
                        filename=final_file_name,
                        s3_path=put_key,
                        file_type=file_type or ("signature" if base_file_name.startswith("signature") else "document"),
                        entity_type=entity_type,
                        entity_id=entity_id
                    )
                    logger.debug(f"Tracked in s3_uploads: {final_file_name}")
                else:
                    # Regular files with entity_id continue through existing flow (application_files)
                    logger.debug(f"File {final_file_name} will be registered via application_files flow")
            except Exception as e:
                # Log but don't fail the upload
                logger.debug(f"S3 tracking check skipped: {str(e)}")
                
    except Exception as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise

    return {
        "message": f"Successfully uploaded {final_file_name} to {BUCKET_NAME}.",
        "fileName": f"{final_file_name}",
        "s3_key": f"{put_key}"
    }

def upload_file(file_path, s3_key=None):
    # If no s3_key provided, fallback to just the filename
    if not s3_key:
        s3_key = file_path.split('/')[-1]
    
    try:
        s3.upload_file(file_path, BUCKET_NAME, s3_key)
        logger.info(f"Successfully uploaded to {BUCKET_NAME}/{s3_key}")
    except Exception as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise
    return f"Successfully uploaded {s3_key} to {BUCKET_NAME}."

def generate_s3_key(file_type: str, file_name: str, entity_id: str = None, 
                    use_date_prefix: bool = True) -> str:
    """
    Generate consistent S3 keys with date-based organization
    
    Args:
        file_type: Type of file ('signed_pfa', 'document', etc.)
        file_name: Name of the file
        entity_id: Application ID, Quote ID, etc.
        use_date_prefix: Whether to add year/month prefix
    
    Returns:
        Formatted S3 key with date and folder structure
    """
    if use_date_prefix:
        now = datetime.now(timezone.utc)
        date_prefix = f"{now.year}/{now.month:02d}/"
    else:
        date_prefix = ""
    
    if file_type == 'signed_pfa' and entity_id:
        return f"{date_prefix}SIGNED_PFA/{entity_id}/{file_name}"
    elif file_type == 'document' and entity_id:
        return f"{date_prefix}DOCUMENTS/{entity_id}/{file_name}"
    elif file_type == 'document':
        # General document upload without specific entity
        return f"{date_prefix}DOCUMENTS/general/{file_name}"
    else:
        return f"{date_prefix}{file_name}" if date_prefix else file_name

def download_from_s3(file_name):
    logger.info(f"Downloading {file_name} from {BUCKET_NAME} to {LOCAL_FILE_PATH}")
    
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
        logger.info(f"Successfully downloaded {file_name}")
    except Exception as e:
        logger.error(f"Error downloading file from S3: {str(e)}")
        raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
    return local_file

async def download_from_s3_async(file_name):
    """Async wrapper for backward compatibility"""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, download_from_s3, file_name)

async def download_from_s3_with_tracking(file_name):
    """
    Enhanced download that checks Phoenix for correct S3 path.
    Checks both s3_uploads and application_files tables.
    
    Args:
        file_name: The name of the file to download
        
    Returns:
        str: Path to the downloaded local file
        
    Raises:
        HTTPException: If file cannot be found or downloaded
    """
    logger.info(f"Attempting to download {file_name} with tracking support")
    
    # Try Phoenix first if tracking is enabled
    if os.environ.get("ENABLE_PHOENIX_FILE_REGISTRATION", "false").lower() == "true":
        try:
            from app.utils.pavo_api import PavoAPI
            pavo_api = PavoAPI()
            
            # First check s3_uploads table (for signatures, signed PFAs)
            response = pavo_api.make_request(
                method='GET',
                endpoint=f'/files/find/{file_name}'
            )
            
            s3_path = None
            if response.status_code == 200:
                data = response.json()
                s3_path = data.get('s3_path')
                if s3_path:
                    logger.info(f"Found in s3_uploads table: {s3_path}")
            
            # If not found in s3_uploads, check application_files table
            if not s3_path:
                response = pavo_api.make_request(
                    method='GET',
                    endpoint=f'/files/path/{file_name}'
                )
                
                if response.status_code == 200:
                    data = response.json()
                    s3_path = data.get('s3_path') or data.get('url')
                    if s3_path:
                        logger.info(f"Found in application_files table: {s3_path}")
            
            # If we found a path in either table, try to download
            if s3_path:
                local_file = os.path.join(LOCAL_FILE_PATH, file_name)
                try:
                    s3.download_file(BUCKET_NAME, s3_path, local_file)
                    logger.info(f"Successfully downloaded from tracked path: {s3_path}")
                    return local_file
                except ClientError as e:
                    if e.response['Error']['Code'] == '404':
                        logger.warning(f"File not found at tracked path {s3_path}, trying fallback")
                    else:
                        logger.error(f"Error downloading from tracked path: {e}")
                except Exception as e:
                    logger.warning(f"Error downloading from tracked path: {e}, trying fallback")
            else:
                logger.debug(f"File {file_name} not found in either Phoenix table")
        except Exception as e:
            logger.debug(f"Phoenix lookup failed, falling back: {e}")
    
    # Fallback to direct download with filename only (for backward compatibility)
    logger.info(f"Falling back to direct download for {file_name}")
    return await download_from_s3_async(file_name)

async def get_from_s3(file_name):
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
        logger.info(f"Successfully downloaded {file_name}")
    except Exception as e:
        logger.error(f"Error downloading file from S3: {str(e)}")
        raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
    
    if not os.path.exists(local_file):
        raise HTTPException(status_code=404, detail=f"File {file_name} not found in temp storage.")
    
    extension = file_name.split('.')[-1]
    extension_type = "text/plain"
    if extension == "png":
        extension_type = "image/png"
    elif extension == "jpg":
        extension_type = "image/jpg"
    elif extension == "jpeg":
        extension_type = "image/jpeg"
    elif extension == "pdf":
        extension_type = "application/pdf"
    elif extension == "docx":
        extension_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    
    return FileResponse(local_file, media_type=extension_type)

async def generate_presigned_url(object_name, expiration=604800): # 7 days
    """Generate a presigned URL using hybrid approach: Phoenix API first, then legacy fallback"""    
    logger.info(f"Generating presigned URL for {object_name} in {BUCKET_NAME}")
    
    # Get retrieval mode from environment
    retrieval_mode = os.environ.get('FILE_RETRIEVAL_MODE', 'hybrid')
    
    # Try Phoenix API first if not in legacy_only mode
    if retrieval_mode in ['hybrid', 'api_only']:
        presigned_url = await _get_presigned_url_from_phoenix(object_name, expiration)
        if presigned_url:
            logger.info(f"Successfully retrieved URL from Phoenix API for {object_name}")
            return presigned_url
        elif retrieval_mode == 'api_only':
            logger.error(f"Failed to get URL from Phoenix API for {object_name} (api_only mode)")
            return None
    
    # Fallback to legacy path guessing if in hybrid or legacy_only mode
    if retrieval_mode in ['hybrid', 'legacy_only']:
        logger.info(f"Using legacy path resolution for {object_name}")
        return await _generate_presigned_url_legacy(object_name, expiration)
    
    return None

async def _get_presigned_url_from_phoenix(object_name, expiration=604800):
    """
    Get presigned URL from Phoenix API.
    Checks both s3_uploads and application_files tables.
    """
    try:
        from app.utils.pavo_api import PavoAPI

        pavo_api = PavoAPI()

        # Extract filename from path (handle both full paths and filenames)
        filename_only = object_name.split('/')[-1]

        # First check s3_uploads table (for signatures, signed PFAs)
        response = pavo_api.make_request(
            method='GET',
            endpoint=f'/files/find/{filename_only}'
        )

        s3_path = None
        if response.status_code == 200:
            data = response.json()
            s3_path = data.get('s3_path')
            if s3_path:
                logger.info(f"Found in s3_uploads table: {s3_path}")

        # If not found in s3_uploads, check application_files table
        if not s3_path:
            response = pavo_api.make_request(
                method='GET',
                endpoint=f'/files/path/{filename_only}'
            )

            if response.status_code == 200:
                data = response.json()
                s3_path = data.get('s3_path')
                if s3_path:
                    logger.info(f"Found in application_files table: {s3_path}")
            else:
                logger.warning(f"Phoenix API returned {response.status_code} for file {filename_only}")

        # Generate presigned URL if we found the path
        if s3_path:
            try:
                url = s3.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': BUCKET_NAME, 'Key': s3_path},
                    ExpiresIn=expiration
                )
                logger.info(f"Generated presigned URL for {s3_path}")
                return url
            except Exception as e:
                logger.error(f"Error generating presigned URL from Phoenix path: {str(e)}")
        else:
            logger.debug(f"File {filename_only} not found in either Phoenix table")

    except Exception as e:
        logger.error(f"Error calling Phoenix API for file {object_name}: {str(e)}")

    return None

async def _generate_presigned_url_legacy(object_name, expiration=604800):
    """Legacy function to generate presigned URL with path guessing"""
    logger.info(f"Legacy: Generating presigned URL for {object_name} in {BUCKET_NAME}")
    
    # List of paths to check for backward compatibility
    paths_to_check = []
    
    # 1. Check root level (legacy)
    paths_to_check.append(object_name)
    
    # 2. If it's a signed PFA, check organized paths
    if "FinanceAgreement" in object_name and "signed" in object_name:
        # Extract both quote and app IDs from filename
        quote_match = re.search(r'qt_([a-zA-Z0-9]+)', object_name)
        app_match = re.search(r'app_([a-zA-Z0-9]+)', object_name)
        
        # Check non-dated paths first
        if quote_match:
            quote_id = quote_match.group()
            # Check non-dated organized path with quote ID
            paths_to_check.append(f"SIGNED_PFA/{quote_id}/{object_name}")
        
        if app_match:
            app_id = app_match.group()
            # Check non-dated organized path with app ID
            paths_to_check.append(f"SIGNED_PFA/{app_id}/{object_name}")
        
        # Check date-based paths for last 3 months
        now = datetime.now(timezone.utc)
        for months_back in range(4):
            check_date = now - relativedelta(months=months_back)
            date_prefix = f"{check_date.year}/{check_date.month:02d}/"
            
            # Try with SIGNED_PFA folder structure
            if "/" in object_name:
                # New format already has path
                paths_to_check.append(f"{date_prefix}{object_name}")
            else:
                # Old format - just filename
                # Try with quote ID path
                if quote_match:
                    paths_to_check.append(f"{date_prefix}SIGNED_PFA/{quote_id}/{object_name}")
                
                # Try with app ID path (this is often the actual storage path)
                if app_match:
                    paths_to_check.append(f"{date_prefix}SIGNED_PFA/{app_id}/{object_name}")
                
                # Try without any ID subfolder
                paths_to_check.append(f"{date_prefix}SIGNED_PFA/{object_name}")
    
    # Check each path until we find the file
    for path in paths_to_check:
        if check_file_exists(BUCKET_NAME, path):
            logger.info(f"File found at: {path}")
            try:
                response = s3.generate_presigned_url('get_object',
                                Params={'Bucket': BUCKET_NAME, 'Key': path},
                                ExpiresIn=expiration
                            )
                logger.info(f"Generated presigned URL for {path}")
                return response
            except Exception as e:
                logger.error(f"Error generating presigned URL for {path}: {str(e)}")
                continue
    
    logger.warning(f"File {object_name} not found in any expected location. Paths checked: {paths_to_check}")
    return None

def check_file_exists(bucket_name, object_name):
    try:
        s3.head_object(Bucket=bucket_name, Key=object_name)
        logger.info(f"File {object_name} exists in {bucket_name}")
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            logger.warning(f"File {object_name} does not exist in {bucket_name}")
            return False
        else:
            logger.error(f"Error checking file existence: {str(e)}")
            raise
        
async def generate_replace_presigned_url(
    filename: str, 
    application_uid: str,
    file_category: str,   # "PFA", "SignedPFA", "Other"
    content_type: str,
    expiration: int = 604800
):
    """
    Generate a presigned URL to share an S3 object.
    
    Rules:
      - PFA or SignedPFA → SIGNED/{applicationUid}/{object_name}
      - Others → DOCUMENTS/{applicationUid}/{object_name}
    """
    logger.info(f"Generating presigned URL for object: {filename}, type: {file_category}, appUid: {application_uid}")

    if not (BUCKET_NAME and filename and application_uid):
        logger.error(f"Missing params. bucket={BUCKET_NAME}, object={filename}, appUid={application_uid}")
        return None

    try:        
        safe_filename  = os.path.basename(unquote(filename))
        now = datetime.now()
        year_month = now.strftime("%Y/%m")

        if file_category in ("PFA", "Signed PFA", "SIGNEDPFA"):
            s3_key = f"{year_month}SIGNED_PFA/{application_uid}/{safe_filename }"
        else:
            s3_key = f"{year_month}DOCUMENTS/{application_uid}/{safe_filename }"

        # verify existence in bucket
        if file_category in ("PFA", "Signed PFA", "SIGNEDPFA"):
            if not check_file_exists(BUCKET_NAME, s3_key):
                logger.warning(f"PFA file not found in bucket: {s3_key}")
                return None

        # generate presigned URL with forced filename
        presigned = s3.generate_replace_presigned_url(
            "put_object",
            Params={
                "Bucket": BUCKET_NAME,
                "Key": s3_key,
                "ContentType": content_type,
            },
            ExpiresIn=expiration,
        )
        logger.info(f"Generated presigned URL for {s3_key}")
        return {"url": presigned, "key": s3_key}

    except Exception as e:
        logger.error(f"Error generating presigned URL: {e}")
        return None        

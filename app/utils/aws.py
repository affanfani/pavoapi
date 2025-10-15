import boto3
import os
from datetime import datetime, timezone
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs
from app.core.log import logger
from fastapi import File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from botocore.exceptions import ClientError
from app.constants import constants
from urllib.parse import unquote

load_dotenv()


s3 = boto3.client('s3', region_name=os.environ.get("AWS_REGION", "us-east-1"))

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")
LOCAL_FILE_PATH = os.environ.get("LOCAL_FILE_PATH", "/tmp/")


logger.info(f"BUCKET_NAME: {BUCKET_NAME}")
logger.info(f"LOCAL_FILE_PATH: {LOCAL_FILE_PATH}")

async def upload_to_s3(file: UploadFile = File(...)):
    file_name = file.filename
    contents = await file.read()

    extension = file_name.split('.')[-1]
    file_name_array = file_name.split('.')[:-1]
    file_name = '.'.join(file_name_array)
    file_key = KsuidMs()
 
    if file_name.startswith("signature"):
        put_key = file_name+"_"+str(file_key)+"."+extension
    else:
        put_key = file_name+"."+extension
    
    file_obj = BytesIO(contents)
    try:
        s3.upload_fileobj(
            Fileobj=file_obj,
            Bucket=BUCKET_NAME,
            Key=put_key
        )
        logger.info(f"Successfully uploaded {put_key} to {BUCKET_NAME}")
    except Exception as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise

    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "fileName": f"{put_key}"
    }

def upload_file(file_path, s3_key=None):
    file_name = file_path.split('/')[-1]
    try:
        s3.upload_file(file_path, BUCKET_NAME, file_name)
        logger.info(f"Successfully uploaded {file_name} to {BUCKET_NAME}")
    except Exception as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise
    return f"Successfully uploaded {file_name} to {BUCKET_NAME}."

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
    """Generate a presigned URL to share an S3 object"""    
    logger.info(f"Generating presigned URL for {object_name} in {BUCKET_NAME}")
    if not check_file_exists(BUCKET_NAME, object_name):
        logger.warning(f"File {object_name} does not exist in {BUCKET_NAME}")
        return None
    try:
        logger.info(f"Generating presigned URL for {object_name} with expiration {expiration} seconds")
        response = s3.generate_presigned_url('get_object',
                        Params={'Bucket': BUCKET_NAME,'Key': object_name},
                        ExpiresIn=expiration
                    )
        logger.info(f"Generated presigned URL: {response}")
    except Exception as e:
        logger.error(f"Error generating presigned URL: {str(e)}")
        return None

    return response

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

async def upload_to_temp_bucket(file_uuid: str, file: UploadFile = File(...)):
    """
    Upload a file to the S3 temporary bucket at the path:
    YYYY/MM/DD/uuid/<file_name>.<ext>
    """
    file_name = file.filename
    contents = await file.read()

    # Extract base name and extension
    extension = file_name.split('.')[-1]
    base_name = '.'.join(file_name.split('.')[:-1])
    file_key = KsuidMs()

    # Rename file if signature
    if base_name.startswith("signature"):
        final_name = f"{base_name}_{file_key}.{extension}"
    else:
        final_name = f"{base_name}.{extension}"

    # Create route in UTC format
    utc_now = datetime.now(timezone.utc)
    date_path = utc_now.strftime("%Y/%m/%d")
    put_key = f"{date_path}/{file_uuid}/{final_name}"

    # Upload to S3
    file_obj = BytesIO(contents)
    try:
        s3.upload_fileobj(
            Fileobj=file_obj,
            Bucket=constants.TEMP_BUCKET_NAME,
            Key=put_key
        )
        logger.info(f"Successfully uploaded {put_key} to {constants.TEMP_BUCKET_NAME}")
    except Exception as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise

    return {
        "message": f"Successfully uploaded {file_name} to {constants.TEMP_BUCKET_NAME}.",
        "fileName": f"{put_key}"
    }
        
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

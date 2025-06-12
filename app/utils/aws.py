import boto3
import os
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs

from fastapi import File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from botocore.exceptions import ClientError
from app.core.log import logger

load_dotenv()

s3 = boto3.client('s3', region_name=os.environ.get("AWS_REGION", "us-east-1"))

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")
LOCAL_FILE_PATH = os.environ.get("LOCAL_FILE_PATH", "/tmp/")

def _upload_to_s3_core(file_obj, s3_key: str) -> str:
    """
    Core S3 upload function used by both upload methods.
    
    Args:
        file_obj: File object or path to upload
        s3_key: S3 key where the file will be stored
        
    Returns:
        str: Success message
        
    Raises:
        HTTPException: If upload fails
    """
    try:
        if isinstance(file_obj, (str, os.PathLike)):
            # Local file path
            s3.upload_file(file_obj, BUCKET_NAME, s3_key)
        else:
            # File-like object (BytesIO, etc.)
            s3.upload_fileobj(file_obj, BUCKET_NAME, s3_key)
        
        return f"Successfully uploaded {s3_key} to {BUCKET_NAME}."
    except ClientError as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload file to S3")
    except Exception as e:
        logger.error(f"Unexpected error uploading file to S3: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload file to S3")

async def upload_to_s3(file: UploadFile = File(...)) -> dict:
    """
    Upload a FastAPI UploadFile to S3 with auto-generated naming.
    
    Args:
        file: FastAPI UploadFile object
        
    Returns:
        dict: Contains success message and generated filename
    """
    file_name = file.filename
    contents = await file.read()

    extension = file_name.split('.')[-1]
    file_name_array = file_name.split('.')[:-1]
    file_name = '.'.join(file_name_array)
    file_key = KsuidMs()
 
    if file_name.startswith("signature"):
        put_key = f"{file_name}_{str(file_key)}.{extension}"
    else:
        put_key = f"{file_name}.{extension}"
    
    file_obj = BytesIO(contents)
    _upload_to_s3_core(file_obj, put_key)
    
    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "fileName": put_key
    }

def upload_file(file_path: str, s3_key: str = None) -> str:
    """
    Upload a local file to S3.
    
    Args:
        file_path: Path to the local file
        s3_key: S3 key where file will be stored. If None, uses filename from path
        
    Returns:
        str: Success message
    """
    if s3_key is None:
        s3_key = os.path.basename(file_path)
    
    return _upload_to_s3_core(file_path, s3_key)

def download_from_s3(file_name):
    logger.info(f"Downloading {file_name} from {BUCKET_NAME} to {LOCAL_FILE_PATH}")
    
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
        return local_file
    except ClientError as e:
        logger.info(f"Error downloading {e}")
        if e.response['Error']['Code'] == "404":
            raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
        else:
            raise HTTPException(status_code=500, detail=f"Error downloading file from S3: {str(e)}")

async def get_from_s3(file_name):
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
    except ClientError as e:
        if e.response['Error']['Code'] == "404":
            raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
        else:
            raise HTTPException(status_code=500, detail=f"Error downloading file from S3: {str(e)}")
    
    if not os.path.exists(local_file):
        raise HTTPException(status_code=404, detail=f"File {file_name} not found in temp storage.")
    
    extension = file_name.split('.')[-1]
    extension_type = "text/plain"
    if extension == "png":
        extension_type = "image/png"
    elif extension in ["jpg", "jpeg"]:
        extension_type = "image/jpeg"
    elif extension == "pdf":
        extension_type = "application/pdf"
    elif extension == "docx":
        extension_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    
    return FileResponse(local_file, media_type=extension_type)

async def generate_presigned_url(object_name, expiration=604800):
    """Generate a presigned URL to share an S3 object"""    
    if not check_file_exists(BUCKET_NAME, object_name):
        return None
    try:
        return s3.generate_presigned_url('get_object',
                        Params={'Bucket': BUCKET_NAME,'Key': object_name},
                        ExpiresIn=expiration
                    )
    except ClientError as e:
        logger.error(f"Error generating presigned URL: {str(e)}")
        return None

def check_file_exists(bucket_name, object_name):
    try:
        s3.head_object(Bucket=bucket_name, Key=object_name)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            return False
        else:
            raise

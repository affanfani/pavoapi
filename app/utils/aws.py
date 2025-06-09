import boto3
import os
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs

from fastapi import File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from botocore.exceptions import ClientError
from app.core.log import logger
from datetime import datetime,timezone

load_dotenv()

s3 = boto3.client('s3', region_name=os.environ.get("AWS_REGION", "us-east-1"))
CURRENT_UTC_DATE = datetime.now(timezone.utc).strftime("%Y/%m/%d")


BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")
LOCAL_FILE_PATH = os.environ.get("LOCAL_FILE_PATH", "/tmp/")



async def upload_to_s3(file: UploadFile = File(...)):
    """
    Upload a file to an S3 bucket using FastAPI's UploadFile.

    This async function handles file uploads to AWS S3, organizing files into different
    folders based on their type (signatures vs other application uploads). It generates
    a unique key using KsuidMs and maintains the original file extension.

    Args:
        file (UploadFile): The file to be uploaded, provided through FastAPI's File handling.

    Returns:
        dict: A dictionary containing:
            - message: Success message with file name and bucket details
            - fileName: The complete S3 key (path) where the file was stored

    Raises:
        HTTPException: Implicitly may raise exceptions during file operations or S3 upload.

    Example:
        >>> file = UploadFile(...)
        >>> result = await upload_to_s3(file)
        >>> print(result["fileName"])  # prints the S3 path of uploaded file
    """
    
    file_name = file.filename
    contents = await file.read()

    extension = file_name.split('.')[-1]
    file_name_array = file_name.split('.')[:-1]
    file_name = '.'.join(file_name_array)
    file_key = KsuidMs()
 
    if file_name.startswith("signature"):
        put_key = f"SIGNATURE/{CURRENT_UTC_DATE}/{file_name}_{str(file_key)}.{extension}"
    else:
        put_key = f"APPLICATION/PORTAL_UPLOADS{CURRENT_UTC_DATE}/{file_name}.{extension}"
    
    file_obj = BytesIO(contents)
    s3.upload_fileobj(
        Fileobj=file_obj,
        Bucket=BUCKET_NAME,
        Key=put_key
    )

    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "fileName": f"{put_key}"
    }

def upload_file(file_path: str, s3_key: str) -> None:
    """
    Upload a file to an S3 bucket.

    This function uploads a file from the local file system to the specified S3 bucket
    using the provided S3 key.

    Args:
        file_path (str): The local path of the file to be uploaded.
        s3_key (str): The S3 key (path) where the file will be stored in the bucket.

    Raises:
        HTTPException: If there's an error during the upload process.

    Example:
        >>> upload_file('/path/to/local/file.txt', 'folder/file.txt')
    """
    try:
        s3.upload_file(file_path, BUCKET_NAME, s3_key)
        logger.info(f"Successfully uploaded file to {BUCKET_NAME} with key: {s3_key}")
    except ClientError as e:
        logger.error(f"Error uploading file to S3: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to upload file to S3")

def download_from_s3(file_name):
    logger.info(f"Downloading {file_name} from {BUCKET_NAME} to {LOCAL_FILE_PATH}")
    
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
        return local_file
    except ClientError as e:
        logger.error(f"Error downloading {e}")
        if e.response['Error']['Code'] == "404":
            raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
        else:
            raise HTTPException(status_code=500, detail=f"Error downloading file from S3: {str(e)}")

async def get_from_s3(file_name):
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
    except ClientError as e:
        logger.error(f"Error downloading file from S3: {str(e)}")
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

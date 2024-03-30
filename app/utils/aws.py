import boto3
from io import BytesIO
import os

from fastapi import File, UploadFile
from aws_lambda_powertools.logging import Logger

logger = Logger(level=os.environ.get("LOG_LEVEL", "INFO"))

AWS_REGION = os.environ.get("AWS_REGION",'us-east-1')

logger.info(f"AWS_REGION {AWS_REGION}")

s3 = boto3.client('s3', region_name=AWS_REGION)

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

logger.info(f"AWS_ACCESS_S3_BUCKET BUCKET_NAME {BUCKET_NAME}")

async def upload_to_s3(file: UploadFile = File(...), agency_uid: str = None, filetype: str = None):
    contents = await file.read()
    
    file_obj = BytesIO(contents)
    s3.upload_fileobj(
        Fileobj=file_obj,
        Bucket=BUCKET_NAME,
        Key=agency_uid+"_"+filetype+"_"+file.filename
    )
    
    return {"message": f"Successfully uploaded {file.filename} to {BUCKET_NAME}."}

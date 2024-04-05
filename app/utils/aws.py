import boto3
from dotenv import load_dotenv
from io import BytesIO
import os

from fastapi import File, UploadFile

load_dotenv()

s3 = boto3.client('s3')

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

async def upload_to_s3(file: UploadFile = File(...), agency_uid: str = None, filetype: str = None):
    contents = await file.read()
    
    file_obj = BytesIO(contents)
    s3.upload_fileobj(
        Fileobj=file_obj,
        Bucket=BUCKET_NAME,
        Key=agency_uid+"_"+filetype+"_"+file.filename
    )
    
    return {"message": f"Successfully uploaded {file.filename} to {BUCKET_NAME}."}

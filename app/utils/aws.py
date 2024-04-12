import boto3
from dotenv import load_dotenv
from io import BytesIO
import os

from fastapi import File, UploadFile

load_dotenv()

s3 = boto3.client('s3')

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

async def upload_to_s3(file: UploadFile = File(...), agency_uid: str = None, filetype: str = None):
    file_name = file.filename
    contents = await file.read()
    
    file_obj = BytesIO(contents)
    s3.upload_fileobj(
        Fileobj=file_obj,
        Bucket=BUCKET_NAME,
        Key=agency_uid+"_"+filetype+"_"+file.filename
    )

    filename_with_plus = file_name.replace(" ", "+")
    
    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "url": f"https://{BUCKET_NAME}.s3.amazonaws.com/{agency_uid}_{filetype}_{filename_with_plus}"
    }
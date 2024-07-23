import boto3
import os
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs

from fastapi import File, UploadFile

load_dotenv()

s3 = boto3.client('s3')

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

async def upload_to_s3(file: UploadFile = File(...)):
    file_name = file.filename
    contents = await file.read()

    extension = file_name.split('.')[-1]
    file_name_array = file_name.split('.')[:-1]
    file_name = '.'.join(file_name_array)
    file_key = KsuidMs()
    
    put_key = file_name+"_"+str(file_key)+"."+extension
    
    file_obj = BytesIO(contents)
    s3.upload_fileobj(
        Fileobj=file_obj,
        Bucket=BUCKET_NAME,
        Key=put_key
    )

    filename_with_plus = put_key.replace(" ", "+")
    
    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "fileName": f"{filename_with_plus}"
    }
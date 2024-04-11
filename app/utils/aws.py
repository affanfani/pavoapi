import boto3
from dotenv import load_dotenv
from io import BytesIO
import os

from fastapi import UploadFile

load_dotenv()

s3 = boto3.client('s3')

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

async def upload_to_s3(uploadFile: UploadFile, agency_uid: str = None, filetype: str = None):
    
    file_name = uploadFile.filename
    file_content = await uploadFile.read()
    filename_with_plus = file_name.replace(" ", "+")

    response = s3.put_object(
        Body=file_content,
        Bucket=BUCKET_NAME,
        Key="agency/"+agency_uid+"_"+filetype+"_"+uploadFile.filename,
        ContentType=uploadFile.content_type,
        ContentEncoding='base64'
    )

    await uploadFile.close()

    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "url": f"https://{BUCKET_NAME}.s3.amazonaws.com/{agency_uid}_{filetype}_{filename_with_plus}"
    }

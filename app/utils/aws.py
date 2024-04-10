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
    eo_file_path = "/tmp/" + agency_uid + "_" + filetype + "_" + file_name
    await uploadFile.seek(0)
    with open(eo_file_path, "wb") as file:
        while True:
            content = await uploadFile.read(1024)  # Read chunks of 1024 bytes
            print(content)
            if not content:
                print("breaking")
                break
            file.write(content)
    await uploadFile.close()
    
    with open(eo_file_path, "rb") as file_to_upload:
        s3.upload_file(
            eo_file_path,
            BUCKET_NAME,
            "/agency/"+agency_uid+"_"+filetype+"_"+file_name,
        )
    os.remove(eo_file_path)

    filename_with_plus = file_name.replace(" ", "+")
    
    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "url": f"https://{BUCKET_NAME}.s3.amazonaws.com/{agency_uid}_{filetype}_{filename_with_plus}"
    }

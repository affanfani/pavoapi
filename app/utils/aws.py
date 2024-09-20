import boto3
import os
from dotenv import load_dotenv
from io import BytesIO
from ksuid import KsuidMs

from fastapi import File, UploadFile, HTTPException
from fastapi.responses import FileResponse
from botocore.exceptions import ClientError

load_dotenv()

s3 = boto3.client('s3', region_name=os.environ.get("AWS_REGION", "us-east-1"))

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")
LOCAL_FILE_PATH = os.environ.get("LOCAL_FILE_PATH", "/tmp/")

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

def upload_file(file_path):
    file_name = file_path.split('/')[-1]
    s3.upload_file(file_path, BUCKET_NAME, file_name)
    return f"Successfully uploaded {file_name} to {BUCKET_NAME}."

def download_from_s3(file_name):
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
    except Exception as e:
        print(f"Error downloading {e}")
        raise HTTPException(status_code=404, detail=f"File {file_name} not found in {BUCKET_NAME}.")
    return local_file

async def get_from_s3(file_name):
    file_name = file_name.replace("+", " ")
    local_file = os.path.join(LOCAL_FILE_PATH, file_name)
    try:
        s3.download_file(BUCKET_NAME, file_name, local_file)
    except Exception as e:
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

async def generate_presigned_url(object_name, expiration=604800):
        """Generate a presigned URL to share an S3 object"""
        if not check_file_exists(BUCKET_NAME, object_name):
            print(f"File '{object_name}' does not exist in bucket '{BUCKET_NAME}'.")
            return None
        try:
            print("---->file:", object_name)
            response = s3.generate_presigned_url('get_object',
                            Params={'Bucket': BUCKET_NAME,'Key': object_name},
                            ExpiresIn=expiration
                        )
        except Exception as e:
            print(f"error: {e}")
            return None

        # The response contains the presigned URL
        return response


def check_file_exists(bucket_name, object_name):
    print(f"Checking existence of object '{object_name}' in bucket '{bucket_name}'")
    try:
        s3.head_object(Bucket=bucket_name, Key=object_name)
        return True
    except ClientError as e:
        if e.response['Error']['Code'] == '404':
            return False
        else:
            print(f"ClientError: {e}")
            raise
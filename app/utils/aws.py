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
    file_content = uploadFile.file
    filename_with_plus = file_name.replace(" ", "+")

    print(get_file_size(uploadFile))

    response = s3.upload_fileobj(
        file_content,
        BUCKET_NAME,
        f"agency/{agency_uid}_{filetype}_{uploadFile.filename}",
        ExtraArgs={
            'ContentType': uploadFile.content_type
        }
    )

    await uploadFile.close()

    return {
        "message": f"Successfully uploaded {file_name} to {BUCKET_NAME}.",
        "url": f"https://{BUCKET_NAME}.s3.amazonaws.com/{agency_uid}_{filetype}_{filename_with_plus}"
    }

def get_file_size(upload_file):
  """
  This function retrieves the size of the uploaded file in bytes.

  Args:
      upload_file: The UploadFile object containing the uploaded file information.

  Returns:
      The size of the uploaded file in bytes, or None if the size cannot be determined.
  """
  try:
    # Access the file object from UploadFile
    file_obj = upload_file.file

    # Check if the file object has a 'len' attribute (common for file-like objects)
    if hasattr(file_obj, 'len'):
      return len(file_obj)
    
    # Fallback for cases where 'len' is not available
    file_obj.seek(0, 2)  # Seek to the end of the file
    return file_obj.tell()  # Get the current position (file size)

  except (IOError, OSError):
    # Handle potential exceptions during file access
    return None
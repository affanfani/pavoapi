import boto3
import base64
from dotenv import load_dotenv
import os

from fastapi import UploadFile

load_dotenv()

s3 = boto3.client('s3')

BUCKET_NAME = os.environ.get("AWS_ACCESS_S3_BUCKET")

async def upload_to_s3(uploadFile: UploadFile, agency_uid: str = None, filetype: str = None):
    
    file_name = uploadFile.filename
    await uploadFile.seek(0)
    file_content = await uploadFile.read()
    file_content_base64 = base64.b64encode(file_content)
    file_content_decoded = base64.b64decode(file_content_base64)
    filename_with_plus = file_name.replace(" ", "+")

    if not file_content:
        raise ValueError("No data read from file")

    print(get_file_size(uploadFile))
    await uploadFile.seek(0)

    uploadFile.file.seek(0, os.SEEK_SET)  # Move back to beginning

    try:
        print(f"Size of file content to upload: {len(file_content)} bytes")
        s3_response = s3.put_object(
            Bucket=BUCKET_NAME,
            Key=f"agency/{agency_uid}_{filetype}_{filename_with_plus}",
            Body=file_content_decoded,
        #    uploadFile.file,
        #    BUCKET_NAME,
        #    f"agency/{agency_uid}_{filetype}_{uploadFile.filename}",
        )
        print('S3 Response: {}'.format(s3_response))
    except Exception as e:
        print(f"Error uploading file: {e}")
        return {"message": "Error uploading file."}
    finally:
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
import fitz
from docx import Document
from fastapi import UploadFile
from app.utils.exceptions import InternalException, BadRequestException
import os

def extract_text_from_pdf(pdf_path: str) -> str:
    text = ""
    try:
        pdf_document = fitz.open(pdf_path)
        num_pages = len(pdf_document)
        
        for page_num in range(num_pages):
            page = pdf_document.load_page(page_num)
            text += page.get_text()
    except Exception as e:
        print(f"An error occurred during PDF extraction: {e}")
        raise InternalException(detail=str(e))
    
    return text

def extract_text_from_docx(docx_path: str) -> str:
    text = ""
    try:
        doc = Document(docx_path)
        for paragraph in doc.paragraphs:
            text += paragraph.text + "\n"
    except Exception as e:
        print(f"An error occurred during DOCX extraction: {e}")
        raise InternalException(detail=str(e))
    
    return text

def contains_phrases(text: str, phrases: list) -> bool:
    text = text.lower()
    return any(phrase.lower() in text for phrase in phrases)

def validate_file_content(file_path: str) -> bool:
    phrases_to_check = ["Certificate of liability insurance", "Professional Liability"]
    
    file_extension = os.path.splitext(file_path)[1].lower()
    
    try:
        if file_extension == '.pdf':
            extracted_text = extract_text_from_pdf(file_path)
        elif file_extension == '.docx':
            extracted_text = extract_text_from_docx(file_path)
        else:
            raise ValueError("Unsupported file type. Only 'pdf' and 'docx' are supported.")
        
        return contains_phrases(extracted_text, phrases_to_check)

    except Exception as e:
        print(f"An error occurred: {e}")
        raise InternalException(detail=str(e))

async def validate_upload_file(file: UploadFile, max_size_mb: int, allowed_mime_types: list) -> None:
    """
    Validates an uploaded file for MIME type and size constraints.

    Args:
        file: The uploaded file to validate
        max_size_mb: Maximum allowed file size in megabytes
        allowed_mime_types: List of allowed MIME types

    Raises:
        BadRequestException: If file validation fails
    """
    # Validate MIME type
    if file.content_type not in allowed_mime_types:
        allowed_types_str = ", ".join(allowed_mime_types)
        raise BadRequestException(
            detail=f"Invalid file type. Only {allowed_types_str} files are allowed. Received: {file.content_type}"
        )

    # Validate file size
    max_size_bytes = max_size_mb * 1024 * 1024  # Convert MB to bytes

    # Read file content to check size
    file_content = await file.read()
    file_size = len(file_content)

    if file_size > max_size_bytes:
        file_size_mb = file_size / (1024 * 1024)
        raise BadRequestException(
            detail=f"File size ({file_size_mb:.2f} MB) exceeds the maximum allowed size of {max_size_mb} MB"
        )

    # Reset file position to beginning so it can be read again for upload
    await file.seek(0)
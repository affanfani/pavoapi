import fitz
from docx import Document
from fastapi import UploadFile
from app.utils.exceptions import InternalException, BadRequestException
from io import BytesIO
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

def validate_pdf_signature(file_content: bytes) -> bool:
    """
    Validates PDF file signature (magic bytes).

    PDF files must start with '%PDF-' (hex: 0x25504446).
    Per PDF spec, this should be at the beginning, but Adobe viewers
    allow it within the first 1024 bytes.

    Args:
        file_content: Raw bytes of the file

    Returns:
        True if valid PDF signature found, False otherwise
    """
    PDF_SIGNATURE = b'%PDF-'

    # Strict check: signature at beginning (PDF spec compliance)
    if file_content.startswith(PDF_SIGNATURE):
        return True

    # Lenient check: signature within first 1024 bytes (Adobe compatibility)
    if len(file_content) >= len(PDF_SIGNATURE):
        header = file_content[:1024]
        if PDF_SIGNATURE in header:
            return True

    return False

def validate_pdf_structure(file_content: bytes) -> bool:
    """
    Validates PDF file structure using PyMuPDF.

    Attempts to open and parse the PDF to ensure it's not corrupted
    and has valid internal structure.

    Args:
        file_content: Raw bytes of the file

    Returns:
        True if PDF structure is valid, False otherwise
    """
    try:
        # Attempt to open PDF from bytes
        pdf_stream = BytesIO(file_content)
        doc = fitz.open(stream=pdf_stream, filetype='pdf')

        # Verify basic PDF properties
        page_count = len(doc)

        # Close the document
        doc.close()

        # Valid PDF should have at least the basic structure
        return True

    except Exception:
        # If PyMuPDF can't open it, it's not a valid PDF
        return False

async def validate_upload_file(file: UploadFile, max_size_mb: int, allowed_mime_types: list) -> None:
    """
    Validates an uploaded file for type, size, and content integrity.

    Performs multi-layer validation:
    1. Magic byte validation (file signature)
    2. File size validation
    3. PDF structure validation (using PyMuPDF)
    4. MIME type validation (defense in depth)

    Args:
        file: The uploaded file to validate
        max_size_mb: Maximum allowed file size in megabytes
        allowed_mime_types: List of allowed MIME types

    Raises:
        BadRequestException: If file validation fails
    """
    # Read file content once for all validations
    file_content = await file.read()
    file_size = len(file_content)

    # Validation 1: Check PDF magic bytes (file signature)
    if not validate_pdf_signature(file_content):
        raise BadRequestException(
            detail="File is not a valid PDF (invalid file signature). Only PDF files are allowed."
        )

    # Validation 2: Check file size
    max_size_bytes = max_size_mb * 1024 * 1024  # Convert MB to bytes
    if file_size > max_size_bytes:
        file_size_mb = file_size / (1024 * 1024)
        raise BadRequestException(
            detail=f"File size ({file_size_mb:.2f} MB) exceeds the maximum allowed size of {max_size_mb} MB"
        )

    # Validation 3: Validate PDF structure integrity
    if not validate_pdf_structure(file_content):
        raise BadRequestException(
            detail="File appears corrupted or is not a valid PDF document. Please upload a valid PDF file."
        )

    # Validation 4: Check MIME type (defense in depth - can be spoofed)
    if file.content_type not in allowed_mime_types:
        allowed_types_str = ", ".join(allowed_mime_types)
        raise BadRequestException(
            detail=f"Invalid content type. Only {allowed_types_str} files are allowed. Received: {file.content_type}"
        )

    # Reset file position to beginning so it can be read again for upload
    await file.seek(0)
import fitz 
from docx import Document  
from app.utils.exceptions import InternalException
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
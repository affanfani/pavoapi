import fitz
import requests
import io
import os  
from PIL import Image
from app.utils.aws import download_from_s3, upload_file


class PDFFormFiller:
    """
    A class to handle PDF form filling operations.
    """

    def __init__(self):
        """
        Initialize the PDFFormFiller instance.
        """
        self.input_pdf_url = None
        self.output_pdf_path = None
        self.field_data = None
        self.image_data = None

    def configure(self, input_pdf_url, output_pdf_path, field_data, image_data):
        """
        Configure the PDFFormFiller with necessary parameters.

        :param input_pdf_url: URL of the PDF file to download.
        :param output_pdf_path: Path to save the modified PDF.
        :param field_data: Dictionary containing field names and values to fill in the PDF.
        :param image_data: Dictionary containing field names and image keys for insertion.
        """
        self.input_pdf_url = input_pdf_url
        self.output_pdf_path = output_pdf_path
        self.field_data = field_data
        self.image_data = image_data

    def download_pdf(self):
        """
        Download the PDF file from the specified URL.

        :return: A byte stream containing the PDF content.
        :raises Exception: If the download fails.
        """
        response = requests.get(self.input_pdf_url)
        if response.status_code == 200:
            return io.BytesIO(response.content)
        else:
            raise Exception(f"Failed to download PDF. Status code: {response.status_code}")
    
    def download_image(self, image_key):
        """
        Download an image from S3 and return its path.

        :param image_key: The key (path) of the image in the S3 bucket.
        :return: The local path to the downloaded image.
        """
        return download_from_s3(image_key)

    def insert_image(self, page, image_path, rect):
        """
        Insert an image into the PDF at a specified rectangle.

        :param page: The page object where the image will be inserted.
        :param image_path: The local path to the image file.
        :param rect: The rectangle (bounding box) specifying where to place the image.
        """
        try:
            img = fitz.Pixmap(image_path)
            page.insert_image(rect, stream=img.tobytes())
        except Exception as e:
            print(f"Error inserting image: {e}")
        finally:
            img = None

    def fill_pdf_single_page(self, pdf_stream):
        """
        Fill the PDF form fields with the provided data and save the result to a file.

        :param pdf_stream: A byte stream containing the PDF content.
        """
        print('Filling PDF form fields.')
        doc = fitz.open(stream=pdf_stream, filetype='pdf')
        page = doc.load_page(0)
        fields = page.widgets()

        for field in fields:
            field_name = field.field_name
            if field_name in self.field_data:
                value = self.field_data[field_name]
                rect = field.rect
                if field.field_type == 2:
                    # Properly set the checkbox value
                    if value:
                        field.field_value = "Yes"
                    else:
                        field.field_value = "Off"
                    field.update()
                    print(f'Set checkbox "{field_name}" to {"checked" if value else "unchecked"}')

                else:
                    fontsize_to_use = 12  
                    fontname_to_use = "helv"
                    # make the text data to get fit as the text is too long
                    if field_name == "Text14":
                        fontsize_to_use = 10
                    
                    # Insert text into the field's bounding box
                    page.insert_textbox(
                        rect, 
                        value, 
                        fontsize=fontsize_to_use,
                        fontname=fontname_to_use,
                        align=1
                    )
                
                    print(f'Inserted text "{value}" into field "{field_name}" at rect {rect}')
            
            elif field_name in self.image_data:
                rect = field.rect
                # Handle image insertion
                image_key = self.image_data[field_name]
                image_path = self.download_image(image_key)
                self.insert_image(page, image_path, rect)
                print(f'Inserted image from "{image_key}" into field "{field_name}" at rect {rect}')

        doc.save(self.output_pdf_path)
        doc.close()
    
    def upload_filled_pdf(self):
        """
        Upload the filled PDF to S3.
        """
        # Print the full path of the filled PDF
        full_path = os.path.abspath(self.output_pdf_path)
        print(f"Full path of the output PDF: {full_path}")

        # Use the provided upload_file function
        upload_message = upload_file(full_path)
        print(upload_message)
    
    def fill_pdf_on_positions(self, field_data, pdf_stream, image_data):
        doc = fitz.open(stream=pdf_stream, filetype='pdf')
        
        # Insert signatures
        if image_data:
            for sig_path, output_size, position in image_data:
                image_path = self.download_image(sig_path)
                image = Image.open(image_path)
                image = image.resize(output_size, Image.LANCZOS)
                resized_sig_path = os.path.join(os.environ.get("LOCAL_FILE_PATH", "/tmp/"), f"resized_{os.path.basename(image_path)}")
                image.save(resized_sig_path)      
                # resized_sig_path = self.resize_image(image_path, output_size)
                page_num, x, y = position
                page = doc[page_num]
                signature_image = Image.open(resized_sig_path)
                signature_rect = fitz.Rect(x, y, x + signature_image.width, y + signature_image.height)
                page.insert_image(signature_rect, filename=resized_sig_path)
        
        # Insert Text
        for page_num, x, y, text in field_data:
            page = doc[page_num]
            page.insert_text((x, y), text, fontsize=12, fontname="helv", fill=(0, 0, 0))
        
        doc.save(self.output_pdf_path)
        doc.close()

    def process_pdf(self, input_pdf_url, output_pdf_path, field_data, image_data):
        """
        Download the PDF and fill the form fields.

        :param input_pdf_url: URL of the PDF file to download.
        :param output_pdf_path: Path to save the modified PDF.
        :param field_data: Dictionary containing field names and values.
        :param image_data: Dictionary containing field names and image keys.
        """
        self.configure(input_pdf_url, output_pdf_path, field_data, image_data)
        if isinstance(field_data, dict):
            pdf_stream = self.download_pdf()
            self.fill_pdf_single_page(pdf_stream)
            self.upload_filled_pdf()
        else:
            pdf_stream = self.download_pdf()
            self.fill_pdf_on_positions(field_data, pdf_stream, image_data)
            self.upload_filled_pdf()

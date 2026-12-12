import io, os
from PIL import Image, UnidentifiedImageError
ALLOWED={"PNG","JPEG","WEBP"}
MAX_BYTES=6*1024*1024

def validate_image(file_storage):
    raw=file_storage.read()
    file_storage.stream.seek(0)
    if len(raw)>MAX_BYTES: raise ValueError("Image exceeds the 6 MB limit.")
    try:
        image=Image.open(io.BytesIO(raw))
        if image.format not in ALLOWED: raise ValueError("Only PNG, JPG/JPEG, and WEBP images are supported.")
        image.verify()
        return image.format
    except (UnidentifiedImageError, OSError):
        raise ValueError("The uploaded file is not a valid supported image.")

def extract_text(file_storage):
    validate_image(file_storage)
    raw=file_storage.read()
    file_storage.stream.seek(0)
    image=Image.open(io.BytesIO(raw)).convert("RGB")
    try:
        import pytesseract
        command=os.getenv("TESSERACT_CMD","").strip()
        if command: pytesseract.pytesseract.tesseract_cmd=command
        text=pytesseract.image_to_string(image,config="--psm 6").strip()
        if len(text)<3:
            raise ValueError("OCR could not read enough text. Retry with a clearer image or enter the text manually.")
        return text
    except pytesseract.TesseractNotFoundError:
        raise ValueError("Tesseract OCR is not installed or not on PATH. Install Tesseract, then retry or enter the text manually.")

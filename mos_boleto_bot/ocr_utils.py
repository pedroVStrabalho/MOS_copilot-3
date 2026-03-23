import os
import io
from typing import List
from PIL import Image, ImageOps, ImageFilter
import pytesseract
import pdfplumber
import pypdfium2 as pdfium
from dotenv import load_dotenv

load_dotenv()

TESSERACT_CMD = os.getenv("TESSERACT_CMD", "").strip()
if TESSERACT_CMD:
    pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD


def preprocess_image(image: Image.Image) -> Image.Image:
    img = image.convert("L")
    img = ImageOps.autocontrast(img)
    img = img.filter(ImageFilter.SHARPEN)
    return img


def image_to_text(image: Image.Image, lang: str = "por+eng") -> str:
    processed = preprocess_image(image)
    text = pytesseract.image_to_string(processed, lang=lang, config="--oem 3 --psm 6")
    return text or ""


def extract_text_from_pdf_native(pdf_path: str) -> str:
    text_parts = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)
    except Exception:
        return ""
    return "\n".join(text_parts).strip()


def render_pdf_to_images(pdf_path: str, scale: float = 2.0) -> List[Image.Image]:
    images = []
    pdf = pdfium.PdfDocument(pdf_path)
    try:
        for i in range(len(pdf)):
            page = pdf[i]
            bitmap = page.render(scale=scale)
            pil_image = bitmap.to_pil()
            images.append(pil_image)
    finally:
        pdf.close()
    return images


def extract_text_from_pdf_with_ocr(pdf_path: str, lang: str = "por+eng") -> str:
    images = render_pdf_to_images(pdf_path, scale=2.5)
    text_parts = [image_to_text(img, lang=lang) for img in images]
    return "\n".join(text_parts).strip()


def extract_text_from_image_file(image_path: str, lang: str = "por+eng") -> str:
    image = Image.open(image_path)
    return image_to_text(image, lang=lang)


def extract_text_from_file(file_path: str, lang: str = "por+eng") -> str:
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".pdf":
        native_text = extract_text_from_pdf_native(file_path)
        if len(native_text) > 80:
            return native_text
        return extract_text_from_pdf_with_ocr(file_path, lang=lang)

    if ext in [".png", ".jpg", ".jpeg", ".bmp", ".tiff", ".webp"]:
        return extract_text_from_image_file(file_path, lang=lang)

    return ""
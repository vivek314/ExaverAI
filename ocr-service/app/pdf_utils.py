from pdf2image import convert_from_bytes
from PIL import Image


def pdf_to_images(file_bytes: bytes, dpi: int = 200) -> list[Image.Image]:
    return convert_from_bytes(file_bytes, dpi=dpi)

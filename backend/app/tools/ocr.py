import mimetypes
import time

import httpx

from app.config import settings
from app.dependencies import get_supabase
from app.schemas.ocr import OCRResult

BUCKET = "documents"


def ocr_extract(file_id: str) -> OCRResult:
    supabase = get_supabase()
    response = supabase.storage.from_(BUCKET).download(file_id)
    if not response:
        raise FileNotFoundError(f"File not found in storage: {file_id}")
    file_bytes = response

    filename = file_id.split("/")[-1]
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"

    result = _call_ocr_service(file_bytes, filename, content_type)

    if result.confidence < settings.ocr_confidence_threshold:
        try:
            gemini_result = _gemini_vision_fallback(file_bytes, content_type)
            if gemini_result.confidence > result.confidence:
                return gemini_result
        except Exception:
            pass  # quota/rate-limit: return best Tesseract result

    return result


def _call_ocr_service(file_bytes: bytes, filename: str, content_type: str) -> OCRResult:
    url = f"{settings.ocr_service_url}/ocr"
    try:
        return _post_to_ocr(url, file_bytes, filename, content_type)
    except httpx.ConnectError:
        time.sleep(1)
        try:
            return _post_to_ocr(url, file_bytes, filename, content_type)
        except httpx.ConnectError as e:
            raise RuntimeError(f"OCR service unreachable after retry: {e}") from e


def _post_to_ocr(url: str, file_bytes: bytes, filename: str, content_type: str) -> OCRResult:
    with httpx.Client(timeout=60.0) as client:
        response = client.post(url, files={"file": (filename, file_bytes, content_type)})
        response.raise_for_status()
        return OCRResult(**response.json())


def _gemini_vision_fallback(file_bytes: bytes, content_type: str = "image/jpeg") -> OCRResult:
    import google.generativeai as genai

    genai.configure(api_key=settings.gemini_api_key)
    model = genai.GenerativeModel("gemini-2.0-flash")
    response = model.generate_content(
        [
            "Extract all text from this document. Return only the extracted text, nothing else.",
            {"mime_type": "image/jpeg", "data": file_bytes},
        ]
    )
    text = response.text or ""
    return OCRResult(text=text, confidence=0.85, blocks=[])

import pytesseract
from fastapi import APIRouter, HTTPException, UploadFile
from PIL import Image
import io

from app.pdf_utils import pdf_to_images
from app.preprocess import preprocess_image

router = APIRouter()

SUPPORTED_TYPES = {
    "application/pdf",
    "image/jpeg",
    "image/png",
    "image/tiff",
}


@router.post("/ocr")
async def run_ocr(file: UploadFile):
    content_type = file.content_type or ""
    if content_type not in SUPPORTED_TYPES:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported file type: {content_type}. Supported: {sorted(SUPPORTED_TYPES)}",
        )

    file_bytes = await file.read()

    try:
        if content_type == "application/pdf":
            images = pdf_to_images(file_bytes)
        else:
            images = [Image.open(io.BytesIO(file_bytes))]

        all_text: list[str] = []
        all_blocks: list[dict] = []
        confidences: list[float] = []

        for image in images:
            processed = preprocess_image(image)
            data = pytesseract.image_to_data(
                processed, output_type=pytesseract.Output.DICT
            )
            page_text = pytesseract.image_to_string(processed)
            all_text.append(page_text)

            page_confs = [
                c for c in data["conf"] if isinstance(c, (int, float)) and c >= 0
            ]
            if page_confs:
                confidences.extend(page_confs)

            for i, word in enumerate(data["text"]):
                if word.strip():
                    all_blocks.append(
                        {
                            "text": word,
                            "conf": data["conf"][i],
                            "left": data["left"][i],
                            "top": data["top"][i],
                            "width": data["width"][i],
                            "height": data["height"][i],
                        }
                    )

        mean_confidence = (sum(confidences) / len(confidences) / 100.0) if confidences else 0.0
        mean_confidence = max(0.0, min(1.0, mean_confidence))

        return {
            "text": "\n\n".join(all_text).strip(),
            "confidence": round(mean_confidence, 4),
            "blocks": all_blocks,
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {e}")

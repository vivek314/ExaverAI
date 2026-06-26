from fastapi import FastAPI

from app.routers import ocr

app = FastAPI(title="Xaver.ai OCR Service", version="0.1.0")

app.include_router(ocr.router)


@app.get("/health")
def health():
    return {"status": "ok"}

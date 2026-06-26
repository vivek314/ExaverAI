from fastapi import FastAPI

from app.config import settings  # noqa: F401 — validates env at startup
from app.routers import dev

app = FastAPI(title="Xaver.ai Backend", version="0.1.0")

app.include_router(dev.router)


@app.get("/health")
def health():
    return {"status": "ok"}

# Xaver.ai — AI Associate for CA Firms

Xaver.ai is an AI-powered associate that handles the mechanical work of a junior accountant inside an Indian CA firm: document collection, GST reconciliation, drafting notice replies, client follow-ups, and internal Q&A — with every output routed through a human review queue before anything leaves the firm.

## Quick Start

1. **Copy env template and fill in credentials:**
   ```bash
   cp .env.example .env
   # edit .env with your Supabase, OpenAI, Gemini keys
   ```

2. **Apply database migrations:**
   ```bash
   cd db
   supabase db push
   ```

3. **Start services locally:**
   ```bash
   docker compose -f infra/docker-compose.yml up --build
   ```

4. **Verify:**
   - Backend health: `curl http://localhost:8000/health`
   - OCR service health: `curl http://localhost:8001/health`

## Repo Structure

```
backend/        FastAPI app, LangGraph graph, agents, tools, Pydantic schemas
ocr-service/    Tesseract FastAPI microservice + image preprocessing
ingestion/      Corpus crawlers, chunker, embedder, versioning job
db/             Supabase migrations (schema + RLS policies)
frontend/       React app (worklist, client view, review queue, chat)
tests/          Per-phase tests
infra/          docker-compose, env templates
```

See `PROJECT.md` for the full engineering spec and `PROJECT_vision.md` for product context.

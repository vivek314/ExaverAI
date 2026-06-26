from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # LLM APIs
    openai_api_key: str
    gemini_api_key: str

    # Supabase
    supabase_url: str
    supabase_service_key: str
    supabase_anon_key: str
    supabase_db_url: str = ""  # direct postgres URL for LangGraph checkpointer

    # Embeddings
    embedding_model: str = "text-embedding-3-large"

    # WhatsApp
    whatsapp_token: str = ""
    whatsapp_phone_id: str = ""

    # Email
    email_host: str = ""
    email_user: str = ""
    email_pass: str = ""

    # Extraction
    openai_extraction_model: str = "gpt-4o-mini"

    # Internal services
    ocr_service_url: str = "http://ocr-service:8001"
    ocr_confidence_threshold: float = 0.7

    # Reconciliation fuzzy-match tolerances
    recon_fuzzy_tolerance_pct: float = 1.0
    recon_fuzzy_hard_cap_inr: float = 500.0

    # Observability (optional)
    langsmith_api_key: str = ""


settings = Settings()

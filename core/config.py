from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    domain: str
    data_source: str
    excel_file_path: Path
    google_sheet_id: str
    google_sheet_gid: str
    google_service_account_json: str
    postgres_host: str
    postgres_port: str
    postgres_db: str
    postgres_user: str
    postgres_password: str
    use_llm: bool
    ollama_host: str
    ollama_model: str
    use_rag: bool
    chroma_host: str
    chroma_port: str
    chroma_collection: str
    ollama_embed_model: str


def get_settings() -> Settings:
    load_dotenv()
    return Settings(
        domain=os.getenv("DOMAIN", "attendance"),
        data_source=os.getenv("DATA_SOURCE", "google_sheets_public"),
        excel_file_path=Path(os.getenv("EXCEL_FILE_PATH", "data/StudentData.xlsx")),
        google_sheet_id=os.getenv("GOOGLE_SHEET_ID", ""),
        google_sheet_gid=os.getenv("GOOGLE_SHEET_GID", "0"),
        google_service_account_json=os.getenv("GOOGLE_SERVICE_ACCOUNT_JSON", ""),
        postgres_host=os.getenv("POSTGRES_HOST", "localhost"),
        postgres_port=os.getenv("POSTGRES_PORT", "5432"),
        postgres_db=os.getenv("POSTGRES_DB", "ecommerce"),
        postgres_user=os.getenv("POSTGRES_USER", "admin"),
        postgres_password=os.getenv("POSTGRES_PASSWORD", "admin"),
        use_llm=os.getenv("USE_LLM", "false").strip().lower() == "true",
        ollama_host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:1b"),
        use_rag=os.getenv("USE_RAG", "false").strip().lower() == "true",
        chroma_host=os.getenv("CHROMA_HOST", "localhost"),
        chroma_port=os.getenv("CHROMA_PORT", "8000"),
        chroma_collection=os.getenv("CHROMA_COLLECTION", "attendance_summaries"),
        ollama_embed_model=os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
    )

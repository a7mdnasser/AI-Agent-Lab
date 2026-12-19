"""Central configuration (loaded from .env)."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:3b"
    embedding_model: str = "nomic-embed-text"

    temperature: float = 0.2
    max_tokens: int = 1024

    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k: int = 4
    chroma_dir: str = str(BASE_DIR / "chroma_db")
    docs_dir: str = str(BASE_DIR / "data" / "docs")


@lru_cache
def get_settings() -> Settings:
    return Settings()

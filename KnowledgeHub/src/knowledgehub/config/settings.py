"""Simple environment settings."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(PROJECT_ROOT / ".env"), env_file_encoding="utf-8", extra="ignore")

    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    EMBEDDING_MODEL: str = "models/gemini-embedding-001"
    CHROMA_PERSIST_DIR: str = "storage/chroma_db"
    CACHE_DIR: str = "storage/cache"
    CHECKPOINT_DIR: str = "storage/checkpoints"
    DATABASE_URL: str = "sqlite:///storage/application.db"
    LOG_LEVEL: str = "INFO"
    APP_ENV: str = "development"
    CHROMA_COLLECTION: str = "knowledgehub_docs"

    @property
    def project_root(self) -> Path: return PROJECT_ROOT
    @property
    def data_dir(self) -> Path: return PROJECT_ROOT / "data"
    @property
    def raw_data_dir(self) -> Path: return self.data_dir / "raw"
    @property
    def synthetic_db_dir(self) -> Path: return self.data_dir / "synthetic_db"
    @property
    def chroma_dir(self) -> Path: return PROJECT_ROOT / self.CHROMA_PERSIST_DIR
    @property
    def cache_dir(self) -> Path: return PROJECT_ROOT / self.CACHE_DIR
    @property
    def sqlite_path(self) -> Path: return PROJECT_ROOT / self.DATABASE_URL.replace("sqlite:///", "")

    def has_live_gemini_key(self) -> bool:
        k = (self.GEMINI_API_KEY or "").strip()
        return bool(k) and "your_" not in k.lower()


def get_settings() -> Settings:
    return Settings()

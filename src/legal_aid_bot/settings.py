from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    app_name: str = "AI-Powered Legal Aid Chatbot"
    app_env: str = "development"

    legal_docs_dir: Path = Path("data/legal_documents")
    vector_db_dir: Path = Field(default=Path("data/processed/chroma"), alias="VECTOR_DB_DIR")
    collection_name: str = "legal_ground_truth"

    hf_token: str | None = Field(default=None, alias="HF_TOKEN")
    hf_llm_model_id: str = Field(
        default="Qwen/Qwen2.5-72B-Instruct",
        alias="HF_LLM_MODEL_ID",
    )
    hf_embedding_model_id: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="HF_EMBEDDING_MODEL_ID",
    )
    embedding_backend: str = "local"

    retrieval_top_k: int = 6
    response_citation_count: int = 3
    chunk_size_words: int = 220
    chunk_overlap_words: int = 50
    min_relevance_score: float = 0.35
    max_generation_tokens: int = 800

    ocr_languages: str = Field(default="eng+hin", alias="OCR_LANGUAGES")

    included_source_folders: tuple[str, ...] = (
        "statutes",
        "gazette_pdfs",
        "judgments",
        "forms_and_templates",
        "translations",
    )

    @property
    def resolved_legal_docs_dir(self) -> Path:
        return self.legal_docs_dir.resolve()

    @property
    def resolved_vector_db_dir(self) -> Path:
        return self.vector_db_dir.resolve()

    @property
    def cleaned_hf_token(self) -> str | None:
        if not self.hf_token:
            return None
        if self.hf_token in {"paste_your_huggingface_token_here", "your_huggingface_token_here"}:
            return None
        return self.hf_token


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


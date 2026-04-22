from __future__ import annotations

from pydantic import BaseModel, Field


class Citation(BaseModel):
    source: str
    excerpt: str
    score: float
    metadata: dict[str, str | int | float | bool | None] = Field(default_factory=dict)


class ChatHistoryTurn(BaseModel):
    query: str
    answer: str


class ChatRequest(BaseModel):
    query: str = Field(min_length=3, max_length=4000)
    history: list[ChatHistoryTurn] = Field(default_factory=list)


class ChatResponse(BaseModel):
    answer: str
    disclaimer: str
    citations: list[Citation] = Field(default_factory=list)
    rejected: bool = False
    reason: str | None = None
    used_fallback_generation: bool = False


class IngestResponse(BaseModel):
    files_scanned: int
    documents_loaded: int
    chunks_indexed: int
    collection_name: str


class ScanResponse(BaseModel):
    files_scanned: int
    supported_files: list[str]
    source_folders: list[str]
    index_size: int


class DraftRequest(BaseModel):
    document_type: str
    fields: dict[str, str] = Field(default_factory=dict)


class DraftResponse(BaseModel):
    title: str
    body: str
    disclaimer: str
    document_type: str


from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass

from legal_aid_bot.document_loader import SourceDocument


@dataclass
class ChunkRecord:
    chunk_id: str
    text: str
    metadata: dict[str, str | int | float | bool]


# ---------------------------------------------------------------------------
# Section-aware splitting patterns for Indian legal texts
# ---------------------------------------------------------------------------
_SECTION_PATTERNS = [
    # "Section 123." or "Section 123 —" or "123."
    re.compile(r"(?:^|\n)(?=(?:Section|SECTION|Sec\.)\s+\d+[\.\s—\-])"),
    # "CHAPTER IV" or "Chapter 4" or "PART III"
    re.compile(r"(?:^|\n)(?=(?:CHAPTER|Chapter|PART|Part)\s+[IVXLCDM\d]+)"),
    # "Article 21" (Constitution)
    re.compile(r"(?:^|\n)(?=Article\s+\d+[A-Z]?[\.\s—\-])"),
]


def chunk_documents(
    documents: list[SourceDocument],
    chunk_size_words: int,
    chunk_overlap_words: int,
) -> list[ChunkRecord]:
    chunks: list[ChunkRecord] = []
    for document in documents:
        chunks.extend(_chunk_single_document(document, chunk_size_words, chunk_overlap_words))
    return chunks


def _chunk_single_document(
    document: SourceDocument,
    chunk_size_words: int,
    chunk_overlap_words: int,
) -> list[ChunkRecord]:
    text = document.text.strip()
    if not text:
        return []

    # Try section-aware splitting first for legal PDFs
    is_legal_pdf = document.metadata.get("file_type") == ".pdf"
    if is_legal_pdf:
        sections = _split_by_sections(text)
        if len(sections) >= 2:
            # Found section boundaries — chunk each section independently
            records: list[ChunkRecord] = []
            for section_idx, section_text in enumerate(sections):
                section_chunks = _sliding_window_chunks(
                    section_text, chunk_size_words, chunk_overlap_words
                )
                for chunk_idx, chunk_text in enumerate(section_chunks):
                    records.append(
                        _make_chunk_record(
                            document, chunk_text,
                            chunk_index=len(records),
                            start_word=0,
                            end_word=len(chunk_text.split()),
                        )
                    )
            return records

    # Fallback: plain sliding window
    all_chunks = _sliding_window_chunks(text, chunk_size_words, chunk_overlap_words)
    records = []
    word_pos = 0
    for chunk_idx, chunk_text in enumerate(all_chunks):
        n_words = len(chunk_text.split())
        records.append(
            _make_chunk_record(
                document, chunk_text,
                chunk_index=chunk_idx,
                start_word=word_pos,
                end_word=word_pos + n_words,
            )
        )
        word_pos += n_words - chunk_overlap_words
    return records


def _split_by_sections(text: str) -> list[str]:
    """Split text at legal section/chapter boundaries."""
    for pattern in _SECTION_PATTERNS:
        parts = pattern.split(text)
        # Filter out empty/whitespace-only fragments
        parts = [p.strip() for p in parts if p.strip()]
        if len(parts) >= 2:
            return parts
    return [text]


def _sliding_window_chunks(
    text: str,
    chunk_size_words: int,
    chunk_overlap_words: int,
) -> list[str]:
    """Split text into overlapping word-count windows."""
    words = text.split()
    if not words:
        return []

    chunks: list[str] = []
    start = 0
    while start < len(words):
        end = min(len(words), start + chunk_size_words)
        chunk_text = " ".join(words[start:end]).strip()
        if chunk_text:
            chunks.append(chunk_text)
        if end == len(words):
            break
        start = max(0, end - chunk_overlap_words)
    return chunks


def _make_chunk_record(
    document: SourceDocument,
    chunk_text: str,
    chunk_index: int,
    start_word: int,
    end_word: int,
) -> ChunkRecord:
    """Create a ChunkRecord with deterministic ID from content + metadata."""
    offset = (
        document.metadata.get("page_number")
        or document.metadata.get("row_number")
        or document.metadata.get("record_number")
        or "0"
    )
    raw_id = f"{document.source_path}:{offset}:{chunk_index}:{chunk_text}"
    chunk_id = hashlib.sha1(raw_id.encode("utf-8")).hexdigest()

    metadata = dict(document.metadata)
    metadata.update({
        "title": document.title,
        "source_path": document.source_path,
        "chunk_index": chunk_index,
        "start_word": start_word,
        "end_word": end_word,
    })
    return ChunkRecord(chunk_id=chunk_id, text=chunk_text, metadata=metadata)

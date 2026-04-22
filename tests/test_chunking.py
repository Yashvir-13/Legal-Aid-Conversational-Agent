from __future__ import annotations

import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.chunking import chunk_documents, _split_by_sections  # noqa: E402
from legal_aid_bot.document_loader import SourceDocument  # noqa: E402


def _make_doc(text: str, file_type: str = ".txt") -> SourceDocument:
    return SourceDocument(
        text=text,
        title="test",
        source_path="/test.pdf",
        metadata={"file_name": "test.pdf", "file_type": file_type},
    )


def test_chunk_documents_creates_overlap():
    long_text = " ".join([f"word{i}" for i in range(500)])
    docs = [_make_doc(long_text)]
    chunks = chunk_documents(docs, chunk_size_words=200, chunk_overlap_words=30)
    assert len(chunks) >= 3
    # Check overlap: last words of chunk 0 should appear in chunk 1
    c0_words = chunks[0].text.split()
    c1_words = chunks[1].text.split()
    overlap = set(c0_words[-30:]).intersection(set(c1_words[:30]))
    assert len(overlap) > 0


def test_section_aware_splitting():
    text = (
        "Section 1. Some preamble text.\n"
        "Section 2. Second section content here.\n"
        "Section 3. Third section content."
    )
    parts = _split_by_sections(text)
    assert len(parts) >= 2


def test_section_splitting_with_chapters():
    text = (
        "CHAPTER I PRELIMINARY\nSome intro.\n"
        "CHAPTER II OFFENCES\nOffence details.\n"
        "CHAPTER III PENALTIES\nPenalty info."
    )
    parts = _split_by_sections(text)
    assert len(parts) >= 2


def test_section_splitting_fallback_for_plain_text():
    """Non-structured text should return the whole text as one part."""
    text = "This is just plain text without sections."
    parts = _split_by_sections(text)
    assert len(parts) == 1
    assert parts[0] == text


def test_pdf_uses_section_aware_chunking():
    """PDFs with section headers should split more granularly."""
    text = "\n".join([f"Section {i}. Content for section {i} " + "extra " * 50 for i in range(1, 6)])
    docs = [_make_doc(text, file_type=".pdf")]
    chunks = chunk_documents(docs, chunk_size_words=100, chunk_overlap_words=20)
    # Should produce more chunks than a naive split
    assert len(chunks) >= 4


def test_empty_document_produces_no_chunks():
    docs = [_make_doc("")]
    chunks = chunk_documents(docs, chunk_size_words=200, chunk_overlap_words=30)
    assert len(chunks) == 0

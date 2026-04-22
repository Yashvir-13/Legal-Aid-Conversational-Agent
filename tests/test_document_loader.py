from __future__ import annotations

import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from legal_aid_bot.document_loader import (  # noqa: E402
    _is_valid_pdf,
    _load_text,
    _deduplicate,
    SourceDocument,
)


def test_load_text_file(tmp_path):
    f = tmp_path / "test.txt"
    f.write_text("Hello legal world", encoding="utf-8")
    docs = _load_text(f)
    assert len(docs) == 1
    assert docs[0].text == "Hello legal world"
    assert docs[0].metadata["file_type"] == ".txt"


def test_load_empty_text_file(tmp_path):
    f = tmp_path / "empty.txt"
    f.write_text("", encoding="utf-8")
    docs = _load_text(f)
    assert len(docs) == 0


def test_is_valid_pdf_rejects_html(tmp_path):
    f = tmp_path / "fake.pdf"
    f.write_bytes(b"<html><body>not a pdf</body></html>")
    assert _is_valid_pdf(f) is False


def test_is_valid_pdf_accepts_real_header(tmp_path):
    f = tmp_path / "real.pdf"
    f.write_bytes(b"%PDF-1.4 fake content")
    assert _is_valid_pdf(f) is True


def test_deduplication():
    docs = [
        SourceDocument(text="same content", title="a", source_path="a.txt", metadata={}),
        SourceDocument(text="same content", title="b", source_path="b.txt", metadata={}),
        SourceDocument(text="different content", title="c", source_path="c.txt", metadata={}),
    ]
    result = _deduplicate(docs)
    assert len(result) == 2
    assert result[0].title == "a"
    assert result[1].title == "c"

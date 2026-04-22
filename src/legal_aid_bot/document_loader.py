from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd
from pypdf import PdfReader

from legal_aid_bot.settings import Settings

logger = logging.getLogger(__name__)

SUPPORTED_SUFFIXES = {".csv", ".json", ".md", ".pdf", ".txt"}


@dataclass
class SourceDocument:
    text: str
    title: str
    source_path: str
    metadata: dict[str, str | int | float | bool]


def scan_source_files(settings: Settings) -> list[Path]:
    files: list[Path] = []
    for folder_name in settings.included_source_folders:
        folder = settings.resolved_legal_docs_dir / folder_name
        if not folder.exists():
            continue
        for path in folder.rglob("*"):
            if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES and ".cache" not in path.parts:
                files.append(path)
    return sorted(files)


def load_source_documents(settings: Settings) -> tuple[list[SourceDocument], list[Path]]:
    files = scan_source_files(settings)
    documents: list[SourceDocument] = []

    for path in files:
        suffix = path.suffix.lower()
        try:
            if suffix == ".csv":
                documents.extend(_load_csv(path))
            elif suffix == ".json":
                documents.extend(_load_json(path))
            elif suffix in {".txt", ".md"}:
                documents.extend(_load_text(path))
            elif suffix == ".pdf":
                if not _is_valid_pdf(path):
                    logger.warning("Skipping %s — not a valid PDF (bad magic bytes)", path.name)
                    continue
                documents.extend(_load_pdf(path))
            logger.info("Loaded %s", path.name)
        except Exception as exc:
            logger.warning("Failed to load %s: %s", path.name, exc)
            continue

    filtered = [doc for doc in documents if doc.text.strip()]
    filtered = _deduplicate(filtered)
    logger.info("Loaded %d documents from %d files (%d after dedup)", len(documents), len(files), len(filtered))
    return filtered, files


def _load_text(path: Path) -> list[SourceDocument]:
    text = path.read_text(encoding="utf-8", errors="ignore").strip()
    if not text:
        return []
    return [
        SourceDocument(
            text=text,
            title=path.stem,
            source_path=str(path),
            metadata={"file_name": path.name, "file_type": path.suffix.lower()},
        )
    ]


def _load_csv(path: Path) -> list[SourceDocument]:
    frame = pd.read_csv(path).fillna("")
    documents: list[SourceDocument] = []
    for index, row in frame.iterrows():
        row_dict = {str(key): _safe_scalar(value) for key, value in row.to_dict().items()}
        parts = [f"{key}: {value}" for key, value in row_dict.items() if str(value).strip()]
        if not parts:
            continue
        title = _pick_title(row_dict, fallback=f"{path.stem} row {index + 1}")
        documents.append(
            SourceDocument(
                text="\n".join(parts),
                title=title,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_type": path.suffix.lower(),
                    "row_number": index + 1,
                },
            )
        )
    return documents


def _load_json(path: Path) -> list[SourceDocument]:
    import json

    payload = json.loads(path.read_text(encoding="utf-8", errors="ignore"))
    records = payload if isinstance(payload, list) else [payload]

    documents: list[SourceDocument] = []
    for index, record in enumerate(records):
        flattened = _flatten_json(record)
        parts = [f"{key}: {value}" for key, value in flattened.items() if str(value).strip()]
        if not parts:
            continue
        title = _pick_title(flattened, fallback=f"{path.stem} item {index + 1}")
        documents.append(
            SourceDocument(
                text="\n".join(parts),
                title=title,
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_type": path.suffix.lower(),
                    "record_number": index + 1,
                },
            )
        )
    return documents


def _is_valid_pdf(path: Path) -> bool:
    """Check PDF magic bytes before attempting to parse."""
    try:
        with open(path, "rb") as fh:
            header = fh.read(5)
        return header == b"%PDF-"
    except Exception:
        return False


def _deduplicate(documents: list[SourceDocument]) -> list[SourceDocument]:
    """Remove documents with identical content hashes."""
    seen: set[str] = set()
    unique: list[SourceDocument] = []
    for doc in documents:
        content_hash = hashlib.md5(doc.text.encode("utf-8")).hexdigest()
        if content_hash not in seen:
            seen.add(content_hash)
            unique.append(doc)
    removed = len(documents) - len(unique)
    if removed:
        logger.info("Deduplication removed %d duplicate documents", removed)
    return unique


def _load_pdf(path: Path) -> list[SourceDocument]:
    reader = PdfReader(str(path))
    documents: list[SourceDocument] = []

    for page_index, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        documents.append(
            SourceDocument(
                text=text,
                title=f"{path.stem} page {page_index}",
                source_path=str(path),
                metadata={
                    "file_name": path.name,
                    "file_type": path.suffix.lower(),
                    "page_number": page_index,
                },
            )
        )
    return documents


def _flatten_json(value: Any, prefix: str = "") -> dict[str, str]:
    flattened: dict[str, str] = {}

    if isinstance(value, dict):
        for key, nested in value.items():
            child_prefix = f"{prefix}.{key}" if prefix else str(key)
            flattened.update(_flatten_json(nested, child_prefix))
        return flattened

    if isinstance(value, list):
        rendered = ", ".join(str(item) for item in value if str(item).strip())
        if rendered:
            flattened[prefix or "value"] = rendered
        return flattened

    flattened[prefix or "value"] = str(value)
    return flattened


def _pick_title(values: dict[str, Any], fallback: str) -> str:
    candidate_keys = (
        "title",
        "section_title",
        "chapter_title",
        "short_title",
        "case_title",
        "name",
        "id",
    )
    for key in candidate_keys:
        value = values.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return fallback


def _safe_scalar(value: Any) -> str | int | float | bool:
    if isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


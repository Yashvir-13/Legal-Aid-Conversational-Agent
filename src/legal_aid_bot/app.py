from __future__ import annotations

import logging
import time
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from legal_aid_bot.drafting import SUPPORTED_DRAFTS
from legal_aid_bot.rag_service import LegalAidService
from legal_aid_bot.schemas import ChatRequest, ChatResponse, DraftRequest, DraftResponse, IngestResponse, ScanResponse
from legal_aid_bot.settings import Settings, get_settings


# ---------------------------------------------------------------------------
# Simple in-memory rate limiter
# ---------------------------------------------------------------------------
class RateLimiter:
    """Token-bucket style rate limiter keyed by client IP."""

    def __init__(self, max_requests: int = 10, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window = window_seconds
        self._hits: dict[str, list[float]] = defaultdict(list)

    def is_allowed(self, key: str) -> bool:
        now = time.time()
        hits = self._hits[key]
        # Prune old entries
        self._hits[key] = [t for t in hits if now - t < self.window]
        if len(self._hits[key]) >= self.max_requests:
            return False
        self._hits[key].append(now)
        return True


_rate_limiter = RateLimiter(max_requests=10, window_seconds=60)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)-30s | %(levelname)-7s | %(message)s",
    datefmt="%H:%M:%S",
)


BASE_DIR = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@lru_cache(maxsize=1)
def get_service() -> LegalAidService:
    return LegalAidService(get_settings())


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title=settings.app_name)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        service = get_service()
        return templates.TemplateResponse(
            "index.html",
            {
                "request": request,
                "app_name": settings.app_name,
                "llm_model": settings.hf_llm_model_id,
                "embedding_model": settings.hf_embedding_model_id,
                "index_size": service.index.count(),
                "source_folders": settings.included_source_folders,
            },
        )

    @app.get("/health")
    def health():
        service = get_service()
        return {
            "status": "ok",
            "environment": settings.app_env,
            "index_size": service.index.count(),
            "hf_generation_enabled": bool(settings.cleaned_hf_token),
        }

    @app.get("/documents/scan", response_model=ScanResponse)
    def scan_documents():
        return get_service().scan()

    @app.post("/ingest/rebuild", response_model=IngestResponse)
    def rebuild_index():
        return get_service().rebuild_index()

    @app.post("/chat", response_model=ChatResponse)
    def chat(request: ChatRequest, http_request: Request):
        client_ip = http_request.client.host if http_request.client else "unknown"
        if not _rate_limiter.is_allowed(client_ip):
            raise HTTPException(status_code=429, detail="Too many requests. Please wait a moment and try again.")
        return get_service().chat(request)

    @app.post("/drafts/generate", response_model=DraftResponse)
    def draft(request: DraftRequest):
        try:
            return get_service().create_draft(request)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/drafts/fields")
    def draft_fields():
        """Return supported draft types and their required fields."""
        return {
            doc_type: sorted(fields)
            for doc_type, fields in SUPPORTED_DRAFTS.items()
        }

    return app


app = create_app()


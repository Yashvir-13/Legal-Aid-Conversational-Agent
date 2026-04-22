from __future__ import annotations

import logging
from pathlib import Path

from legal_aid_bot.chunking import chunk_documents
from legal_aid_bot.document_loader import load_source_documents, scan_source_files
from legal_aid_bot.drafting import generate_draft
from legal_aid_bot.guardrails import LEGAL_DISCLAIMER, is_off_topic, should_reject
from legal_aid_bot.hf_client import HuggingFaceGateway
from legal_aid_bot.query_expansion import expand_query
from legal_aid_bot.schemas import (
    ChatRequest,
    ChatResponse,
    Citation,
    DraftRequest,
    DraftResponse,
    IngestResponse,
    ScanResponse,
)
from legal_aid_bot.settings import Settings
from legal_aid_bot.vector_index import LegalVectorIndex, SearchHit

logger = logging.getLogger(__name__)


class LegalAidService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.gateway = HuggingFaceGateway(settings)
        self.index = LegalVectorIndex(settings)

    def scan(self) -> ScanResponse:
        files = scan_source_files(self.settings)
        return ScanResponse(
            files_scanned=len(files),
            supported_files=[str(path.relative_to(self.settings.resolved_legal_docs_dir)) for path in files],
            source_folders=list(self.settings.included_source_folders),
            index_size=self.index.count(),
        )

    def rebuild_index(self) -> IngestResponse:
        logger.info("Starting index rebuild")
        documents, files = load_source_documents(self.settings)
        chunks = chunk_documents(
            documents,
            chunk_size_words=self.settings.chunk_size_words,
            chunk_overlap_words=self.settings.chunk_overlap_words,
        )
        logger.info("Chunked %d documents into %d chunks", len(documents), len(chunks))
        if not chunks:
            return IngestResponse(
                files_scanned=len(files),
                documents_loaded=len(documents),
                chunks_indexed=0,
                collection_name=self.settings.collection_name,
            )

        embeddings = self.gateway.embed_texts(chunk.text for chunk in chunks)
        self.index.rebuild(chunks, embeddings)
        logger.info("Index rebuild complete: %d chunks indexed", len(chunks))
        return IngestResponse(
            files_scanned=len(files),
            documents_loaded=len(documents),
            chunks_indexed=len(chunks),
            collection_name=self.settings.collection_name,
        )

    def chat(self, request: ChatRequest) -> ChatResponse:
        if self.index.count() == 0:
            return ChatResponse(
                answer=(
                    "I don't know from the verified knowledge base yet. "
                    "Add your statute or judgment files under data/legal_documents and rebuild the index first."
                ),
                disclaimer=LEGAL_DISCLAIMER,
                rejected=True,
                reason="Knowledge base is empty.",
            )

        if is_off_topic(request.query):
            logger.info("Off-topic query rejected: %r", request.query)
            return ChatResponse(
                answer=(
                    "This question doesn't appear to be related to Indian law. "
                    "I can help with legal queries about statutes, procedures, rights, "
                    "criminal law, constitutional provisions, and more."
                ),
                disclaimer=LEGAL_DISCLAIMER,
                rejected=True,
                reason="Query does not appear to be related to Indian law.",
            )

        expanded_query = expand_query(request.query)
        logger.info("Chat query: %r → expanded: %r", request.query, expanded_query)
        query_embedding = self.gateway.embed_texts([expanded_query])
        hits = self.index.query(query_embedding[0], self.settings.retrieval_top_k)
        logger.info("Top hit score: %.3f from %s", hits[0].score if hits else 0.0, hits[0].metadata.get('file_name', '?') if hits else 'none')
        citations = self._build_citations(hits)
        reject, reason = should_reject(hits, self.settings.min_relevance_score)

        if reject:
            return ChatResponse(
                answer="I don't know based on the verified materials currently indexed in the knowledge base.",
                disclaimer=LEGAL_DISCLAIMER,
                citations=citations,
                rejected=True,
                reason=reason,
            )

        system_prompt = self._system_prompt()
        history = getattr(request, 'history', None) or []
        user_prompt = self._user_prompt(request.query, hits, history)

        try:
            answer = self.gateway.generate_answer(system_prompt, user_prompt)
            return ChatResponse(
                answer=answer,
                disclaimer=LEGAL_DISCLAIMER,
                citations=citations,
            )
        except Exception as exc:
            fallback_answer = self._fallback_answer(hits)
            return ChatResponse(
                answer=(
                    "Hugging Face generation is not available right now, so I am returning an extractive grounded summary instead.\n\n"
                    f"{fallback_answer}"
                ),
                disclaimer=LEGAL_DISCLAIMER,
                citations=citations,
                used_fallback_generation=True,
                reason=str(exc),
            )

    def create_draft(self, request: DraftRequest) -> DraftResponse:
        return generate_draft(request)

    def _build_citations(self, hits: list[SearchHit]) -> list[Citation]:
        citations: list[Citation] = []
        for hit in hits[: self.settings.response_citation_count]:
            source = str(hit.metadata.get("title") or hit.metadata.get("file_name") or Path(str(hit.metadata.get("source_path", ""))).name)
            citations.append(
                Citation(
                    source=source,
                    excerpt=_trim_text(hit.text, 280),
                    score=round(hit.score, 4),
                    metadata=hit.metadata,
                )
            )
        return citations

    def _system_prompt(self) -> str:
        return (
            "You are an Indian legal information assistant working in a retrieval-augmented setup. "
            "Answer only from the supplied context. Do not invent statutes, sections, facts, citations, or case outcomes. "
            "If the context is insufficient, say exactly that you do not know from the verified knowledge base. "
            "Use plain language. Mention practical next steps carefully without presenting them as formal legal advice."
        )

    def _user_prompt(self, query: str, hits: list[SearchHit], history: list[dict] | None = None) -> str:
        context_blocks = []
        for index, hit in enumerate(hits, start=1):
            label = hit.metadata.get("title") or hit.metadata.get("file_name") or f"Source {index}"
            context_blocks.append(
                f"[Source {index}: {label} | score={hit.score:.3f}]\n{hit.text}"
            )
        context = "\n\n".join(context_blocks)

        history_block = ""
        if history:
            turns = []
            for turn in history[-4:]:  # keep last 4 turns to stay within token limits
                q = turn.query if hasattr(turn, 'query') else turn.get('query', '')
                a = turn.answer if hasattr(turn, 'answer') else turn.get('answer', '')
                turns.append(f"User: {q}\nAssistant: {a}")
            history_block = f"Previous conversation:\n{'\n'.join(turns)}\n\n"

        return (
            f"{history_block}"
            f"Question:\n{query}\n\n"
            f"Verified context:\n{context}\n\n"
            "Write a concise answer in plain English and end with: "
            "'This is legal information, not legal advice.'"
        )

    def _fallback_answer(self, hits: list[SearchHit]) -> str:
        lines = []
        for hit in hits[: self.settings.response_citation_count]:
            label = hit.metadata.get("title") or hit.metadata.get("file_name") or "Source"
            lines.append(f"- {label}: {_trim_text(hit.text, 220)}")
        return "\n".join(lines)


def _trim_text(text: str, limit: int) -> str:
    compact = " ".join(text.split())
    if len(compact) <= limit:
        return compact
    return compact[: limit - 3].rstrip() + "..."


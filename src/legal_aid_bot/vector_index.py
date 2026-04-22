from __future__ import annotations

import logging
from dataclasses import dataclass

import chromadb

from legal_aid_bot.chunking import ChunkRecord
from legal_aid_bot.settings import Settings

logger = logging.getLogger(__name__)


@dataclass
class SearchHit:
    text: str
    metadata: dict[str, str | int | float | bool | None]
    distance: float
    score: float


class LegalVectorIndex:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.settings.resolved_vector_db_dir.mkdir(parents=True, exist_ok=True)
        self.client = chromadb.PersistentClient(path=str(self.settings.resolved_vector_db_dir))

    def rebuild(self, chunks: list[ChunkRecord], embeddings) -> None:
        logger.info("Rebuilding collection '%s' with %d chunks", self.settings.collection_name, len(chunks))
        try:
            self.client.delete_collection(self.settings.collection_name)
        except Exception:
            pass

        collection = self.client.create_collection(
            self.settings.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

        batch_size = 64
        total_batches = (len(chunks) + batch_size - 1) // batch_size
        for batch_num, start in enumerate(range(0, len(chunks), batch_size), 1):
            batch = chunks[start : start + batch_size]
            batch_embeddings = embeddings[start : start + batch_size].tolist()
            collection.add(
                ids=[chunk.chunk_id for chunk in batch],
                documents=[chunk.text for chunk in batch],
                metadatas=[dict(chunk.metadata) for chunk in batch],
                embeddings=batch_embeddings,
            )
            logger.info("Indexed batch %d/%d (%d chunks)", batch_num, total_batches, len(batch))

    def count(self) -> int:
        try:
            return self.client.get_collection(self.settings.collection_name).count()
        except Exception:
            return 0

    def query(self, query_embedding, top_k: int) -> list[SearchHit]:
        collection = self.client.get_collection(self.settings.collection_name)
        payload = collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        documents = payload.get("documents", [[]])[0]
        metadatas = payload.get("metadatas", [[]])[0]
        distances = payload.get("distances", [[]])[0]

        hits: list[SearchHit] = []
        for text, metadata, distance in zip(documents, metadatas, distances):
            numeric_distance = float(distance or 0.0)
            score = max(0.0, 1.0 - numeric_distance)
            hits.append(
                SearchHit(
                    text=text,
                    metadata=metadata or {},
                    distance=numeric_distance,
                    score=score,
                )
            )
        return hits


from __future__ import annotations

import logging
from typing import Iterable

import numpy as np
from huggingface_hub import InferenceClient
from sentence_transformers import SentenceTransformer

from legal_aid_bot.settings import Settings

logger = logging.getLogger(__name__)


class HuggingFaceGateway:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.client = InferenceClient(token=settings.cleaned_hf_token, timeout=120)
        self._local_embedding_model: SentenceTransformer | None = None

    def embed_texts(self, texts: Iterable[str]) -> np.ndarray:
        texts = [text for text in texts if text.strip()]
        if not texts:
            return np.zeros((0, 0))

        if self.settings.embedding_backend == "hf_api" and self.settings.cleaned_hf_token:
            try:
                logger.info("Embedding %d texts via HF API (%s)", len(texts), self.settings.hf_embedding_model_id)
                embeddings = [
                    self.client.feature_extraction(
                        text,
                        model=self.settings.hf_embedding_model_id,
                        normalize=True,
                    )
                    for text in texts
                ]
                return np.vstack(embeddings)
            except Exception as exc:
                logger.warning("HF API embedding failed, falling back to local: %s", exc)

        logger.info("Embedding %d texts locally (%s)", len(texts), self.settings.hf_embedding_model_id)
        return self._embed_locally(texts)

    def generate_answer(self, system_prompt: str, user_prompt: str) -> str:
        if not self.settings.cleaned_hf_token:
            raise RuntimeError("HF_TOKEN is not set. Add it to .env before using generated answers.")
        logger.info("Generating answer via %s", self.settings.hf_llm_model_id)

        response = self.client.chat_completion(
            model=self.settings.hf_llm_model_id,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            max_tokens=self.settings.max_generation_tokens,
            temperature=0.1,
            top_p=0.9,
        )
        content = response.choices[0].message.content
        if isinstance(content, str):
            return content.strip()
        return str(content).strip()

    def _embed_locally(self, texts: list[str]) -> np.ndarray:
        if self._local_embedding_model is None:
            self._local_embedding_model = SentenceTransformer(self.settings.hf_embedding_model_id)
        embeddings = self._local_embedding_model.encode(
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embeddings)


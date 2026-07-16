"""Embedding generation and FAISS similarity search."""

from __future__ import annotations

import hashlib
from functools import lru_cache
from typing import List, Optional, Sequence

import numpy as np

from app.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class EmbeddingService:
    """Generate embeddings via local SentenceTransformers or OpenAI."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._local_model = None
        self._openai_client = None
        self._faiss_index = None
        self._faiss_ids: list[str] = []

    def _load_local_model(self):
        if self._local_model is None:
            from sentence_transformers import SentenceTransformer

            logger.info("loading_local_embedding_model", model=self.settings.local_embedding_model)
            self._local_model = SentenceTransformer(self.settings.local_embedding_model)
        return self._local_model

    def embed_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Embed a list of texts into a float32 matrix."""
        cleaned = [t.strip() if t else "" for t in texts]
        if self.settings.use_local_embeddings:
            try:
                model = self._load_local_model()
                vectors = model.encode(cleaned, normalize_embeddings=True, show_progress_bar=False)
                return np.asarray(vectors, dtype=np.float32)
            except Exception as exc:
                logger.warning("local_embeddings_unavailable", error=str(exc))
                return self._hash_embed(cleaned)

        if self.settings.openai_api_key:
            try:
                return self._embed_openai(cleaned)
            except Exception as exc:
                logger.warning("openai_embeddings_failed", error=str(exc))
        return self._hash_embed(cleaned)

    @staticmethod
    def _hash_embed(texts: list[str], dim: int = 384) -> np.ndarray:
        """Deterministic bag-of-tokens embedding fallback (no external model required)."""
        matrix = np.zeros((len(texts), dim), dtype=np.float32)
        for i, text in enumerate(texts):
            tokens = text.lower().split()
            for token in tokens:
                idx = abs(hash(token)) % dim
                matrix[i, idx] += 1.0
            norm = np.linalg.norm(matrix[i])
            if norm > 0:
                matrix[i] /= norm
        return matrix

    def embed_text(self, text: str) -> np.ndarray:
        return self.embed_texts([text])[0]

    def _embed_openai(self, texts: list[str]) -> np.ndarray:
        from openai import OpenAI

        if self._openai_client is None:
            self._openai_client = OpenAI(api_key=self.settings.openai_api_key)
        response = self._openai_client.embeddings.create(
            model=self.settings.openai_embedding_model,
            input=texts,
        )
        vectors = [item.embedding for item in response.data]
        arr = np.asarray(vectors, dtype=np.float32)
        norms = np.linalg.norm(arr, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        return arr / norms

    def cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """Cosine similarity between two vectors."""
        denom = float(np.linalg.norm(a) * np.linalg.norm(b))
        if denom == 0:
            return 0.0
        return float(np.dot(a, b) / denom)

    def batch_similarity(self, query: np.ndarray, corpus: np.ndarray) -> np.ndarray:
        """Return similarity scores of query against each corpus vector."""
        if corpus.size == 0:
            return np.array([], dtype=np.float32)
        scores = corpus @ query
        return scores.astype(np.float32)

    def build_faiss_index(self, vectors: np.ndarray, ids: list[str]) -> None:
        """Build an in-memory FAISS index for candidate ranking."""
        import faiss

        if vectors.ndim != 2 or vectors.shape[0] == 0:
            self._faiss_index = None
            self._faiss_ids = []
            return
        dim = vectors.shape[1]
        index = faiss.IndexFlatIP(dim)
        index.add(vectors.astype(np.float32))
        self._faiss_index = index
        self._faiss_ids = ids

    def search(self, query: np.ndarray, top_k: int = 50) -> list[tuple[str, float]]:
        """Search FAISS index; returns (id, score) pairs."""
        if self._faiss_index is None or not self._faiss_ids:
            return []
        k = min(top_k, len(self._faiss_ids))
        scores, indices = self._faiss_index.search(query.reshape(1, -1).astype(np.float32), k)
        results: list[tuple[str, float]] = []
        for idx, score in zip(indices[0], scores[0]):
            if idx < 0:
                continue
            results.append((self._faiss_ids[idx], float(score)))
        return results


@lru_cache
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


def text_fingerprint(text: str) -> str:
    """Stable hash for caching embeddings."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

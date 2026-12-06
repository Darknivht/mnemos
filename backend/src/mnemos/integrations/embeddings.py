"""Embedding adapter (Phase 2C, ADR-011; ONNX runtime per ADR-016).

Local ONNX sentence-embedding model via fastembed/ONNX Runtime — NOT
OpenRouter: OpenRouter's API is a chat-completion gateway and does not serve
this embedding model; sending embedding requests there would be an
incompatible endpoint (directive C.4). Local embeddings give zero per-call
cost, CPU-only operation (NFR-002) and reproducibility (NFR-007). The adapter
interface allows a future provider swap without touching ingestion/retrieval.

The ONNX runtime was measured at 253 MB peak RSS versus 571 MB for the torch
stack on the same machine and texts, and produces identical vectors (cosine
1.0) for the same weights. Model id and dimensions are unchanged, so stored
vectors remain compatible.

Model identity and dimensions are recorded with every vector (FR-017);
dimension mismatches are typed errors, never silently stored (FR-018).
"""

from __future__ import annotations

import math
import threading
from typing import Protocol

from mnemos.errors import DomainError

EMBEDDING_MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_DIMENSIONS = 384
EMBEDDING_MODEL_VERSION = "v2"  # pinned revision recorded at load time when available


class EmbeddingError(DomainError):
    status_code = 503
    code = "embedding_error"


class Embedder(Protocol):
    model_id: str
    dimensions: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


class LocalEmbedder:
    """Lazy-loaded local ONNX model; thread-safe singleton per process."""

    model_id = EMBEDDING_MODEL_ID
    dimensions = EMBEDDING_DIMENSIONS

    _lock = threading.Lock()
    _model: object | None = None

    def _load(self) -> object:
        with self._lock:
            if self._model is None:
                from fastembed import TextEmbedding

                self._model = TextEmbedding(self.model_id)
            return self._model

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        if any(not t.strip() for t in texts):
            raise EmbeddingError("Cannot embed empty text.")
        if any(len(t) > 10_000 for t in texts):
            raise EmbeddingError("Input exceeds the embedding input limit.")
        try:
            model = self._load()
            vectors = list(model.embed(texts, batch_size=32))  # type: ignore[attr-defined]
        except EmbeddingError:
            raise
        except Exception as exc:
            raise EmbeddingError("Embedding generation failed.") from exc
        # fastembed normalizes this model's output already; normalize here too so
        # the unit-vector guarantee does not depend on a runtime default.
        result: list[list[float]] = []
        for row in vectors:
            values = [float(x) for x in row]
            norm = math.sqrt(sum(v * v for v in values)) or 1.0
            result.append([v / norm for v in values])
        for row in result:
            if len(row) != self.dimensions:
                raise EmbeddingError(
                    f"Embedding dimension mismatch: expected {self.dimensions}, got {len(row)}."
                )
        return result


class HashEmbedder:
    """Deterministic offline stand-in for tests ONLY (never production).

    Produces normalized 384-d vectors from token hashing. Semantically
    meaningless — used to test pipeline mechanics without loading torch.
    """

    model_id = "test/hash-embedder"
    dimensions = EMBEDDING_DIMENSIONS

    def embed(self, texts: list[str]) -> list[list[float]]:
        import hashlib
        import math

        result: list[list[float]] = []
        for text in texts:
            if not text.strip():
                raise EmbeddingError("Cannot embed empty text.")
            vector = [0.0] * self.dimensions
            for token in text.lower().split():
                digest = hashlib.sha256(token.encode("utf-8")).digest()
                index = int.from_bytes(digest[:4], "big") % self.dimensions
                sign = 1.0 if digest[4] % 2 == 0 else -1.0
                vector[index] += sign
            norm = math.sqrt(sum(x * x for x in vector)) or 1.0
            result.append([x / norm for x in vector])
        return result


_default_embedder: Embedder | None = None


def get_embedder() -> Embedder:
    global _default_embedder
    if _default_embedder is None:
        _default_embedder = LocalEmbedder()
    return _default_embedder


def set_embedder(embedder: Embedder | None) -> None:
    """Test/dev injection point. Production uses LocalEmbedder."""
    global _default_embedder
    _default_embedder = embedder

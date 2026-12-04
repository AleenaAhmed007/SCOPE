"""Dense bi-encoder and cross-encoder wrappers (fastembed / onnxruntime).

Both components are optional: if the package or a model is unavailable the
retrieval stack falls back to lexical scoring and reports `dense_available`
/ `reranker_available` in the index metadata, so results are never silently
presented as something they are not.

Models are loaded in a background thread. Request handlers never block on the
first HuggingFace download — they use BM25 until the neural models are ready.

Models:
  * bi-encoder:  BAAI/bge-small-en-v1.5       (384-d, cosine)
  * cross-encoder: Xenova/ms-marco-MiniLM-L-6-v2 (pairwise relevance)
"""

from __future__ import annotations

import os
import threading
from pathlib import Path
from typing import Any, Sequence

import numpy as np

from scope.logging_config import setup_logging

logger = setup_logging()

DENSE_MODEL_NAME = os.getenv("SCOPE_RAG_DENSE_MODEL", "BAAI/bge-small-en-v1.5")
RERANK_MODEL_NAME = os.getenv("SCOPE_RAG_RERANK_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2")
DISABLE_ENV = "SCOPE_RAG_DISABLE_NEURAL"
# Set SCOPE_RAG_WARMUP=0 to skip API startup pre-load (BM25 still works).
WARMUP_ENV = "SCOPE_RAG_WARMUP"

_dense_encoder: Any | None = None
_cross_encoder: Any | None = None
_dense_state = "idle"  # idle | loading | ready | failed
_cross_state = "idle"
_dense_lock = threading.Lock()
_cross_lock = threading.Lock()


def _neural_disabled() -> bool:
    return os.getenv(DISABLE_ENV, "").lower() in {"1", "true", "yes", "off"}


def rag_cache_dir() -> Path:
    """Persistent on-disk cache so models are not re-downloaded from Temp."""
    override = os.getenv("SCOPE_RAG_CACHE_DIR", "").strip()
    if override:
        path = Path(override).expanduser()
    else:
        from scope.config.loader import get_project_root

        path = get_project_root() / "reports" / "models" / "rag_cache"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _normalise(matrix: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0.0] = 1.0
    return (matrix / norms).astype(np.float32)


def _load_dense() -> None:
    global _dense_encoder, _dense_state
    try:
        from fastembed import TextEmbedding

        model = TextEmbedding(model_name=DENSE_MODEL_NAME, cache_dir=str(rag_cache_dir()))
        with _dense_lock:
            _dense_encoder = model
            _dense_state = "ready"
        logger.info("RAG dense encoder ready (%s)", DENSE_MODEL_NAME)
    except Exception as exc:
        with _dense_lock:
            _dense_encoder = None
            _dense_state = "failed"
        logger.warning("RAG dense encoder unavailable: %s", exc)


def _load_cross() -> None:
    global _cross_encoder, _cross_state
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        model = TextCrossEncoder(model_name=RERANK_MODEL_NAME, cache_dir=str(rag_cache_dir()))
        with _cross_lock:
            _cross_encoder = model
            _cross_state = "ready"
        logger.info("RAG cross-encoder ready (%s)", RERANK_MODEL_NAME)
    except Exception as exc:
        with _cross_lock:
            _cross_encoder = None
            _cross_state = "failed"
        logger.warning("RAG cross-encoder unavailable: %s", exc)


def _ensure_loading(kind: str) -> None:
    """Start a background loader once; no-op if already loading/ready/failed."""
    global _dense_state, _cross_state
    if kind == "dense":
        with _dense_lock:
            if _dense_state != "idle":
                return
            _dense_state = "loading"
        threading.Thread(target=_load_dense, name="rag-dense-load", daemon=True).start()
        logger.info("RAG dense encoder loading in background; using BM25 until ready")
        return
    with _cross_lock:
        if _cross_state != "idle":
            return
        _cross_state = "loading"
    threading.Thread(target=_load_cross, name="rag-cross-load", daemon=True).start()
    logger.info("RAG cross-encoder loading in background; skipping rerank until ready")


def warmup_neural_models(*, background: bool = True) -> dict[str, str]:
    """Pre-download/load RAG models so the first Documents query is not cold.

    Call at API startup (background) or from ``scripts/warmup_rag_models.py``.
    """
    if _neural_disabled():
        return {"dense": "disabled", "reranker": "disabled"}
    if os.getenv(WARMUP_ENV, "1").lower() in {"0", "false", "no", "off"}:
        return {"dense": "skipped", "reranker": "skipped"}
    if background:
        _ensure_loading("dense")
        _ensure_loading("cross")
        return {"dense": _dense_state, "reranker": _cross_state}
    _ensure_loading("dense")
    _ensure_loading("cross")
    # Block until both finish (setup script / offline prep).
    for _ in range(600):  # up to ~10 minutes
        if _dense_state not in {"idle", "loading"} and _cross_state not in {"idle", "loading"}:
            break
        threading.Event().wait(1.0)
    return {"dense": _dense_state, "reranker": _cross_state}


def get_dense_encoder() -> Any | None:
    """Return the bi-encoder if ready; otherwise start background load and return None."""
    if _neural_disabled():
        return None
    with _dense_lock:
        if _dense_state == "ready":
            return _dense_encoder
        if _dense_state in {"loading", "failed"}:
            return None
    _ensure_loading("dense")
    return None


def get_cross_encoder() -> Any | None:
    """Return the reranker if ready; otherwise start background load and return None."""
    if _neural_disabled():
        return None
    with _cross_lock:
        if _cross_state == "ready":
            return _cross_encoder
        if _cross_state in {"loading", "failed"}:
            return None
    _ensure_loading("cross")
    return None


def encode_passages(texts: Sequence[str]) -> np.ndarray | None:
    """Normalised dense vectors for a batch of passages (None if unavailable)."""
    encoder = get_dense_encoder()
    if encoder is None or not texts:
        return None
    try:
        vectors = np.asarray(list(encoder.embed(list(texts))), dtype=np.float32)
    except Exception:
        return None
    return _normalise(vectors)


def encode_query(text: str) -> np.ndarray | None:
    """Normalised dense vector for a single query (None if unavailable)."""
    encoded = encode_passages([text])
    return None if encoded is None else encoded[0]


def rerank(query: str, passages: Sequence[str]) -> list[float] | None:
    """Cross-encoder relevance scores for (query, passage) pairs."""
    encoder = get_cross_encoder()
    if encoder is None or not passages:
        return None
    try:
        scores = list(encoder.rerank(query, list(passages)))
    except Exception:
        return None
    return [float(score) for score in scores]


def neural_availability() -> dict[str, Any]:
    """Report availability without forcing a model download."""
    if _neural_disabled():
        return {
            "dense_available": False,
            "reranker_available": False,
            "reason": f"{DISABLE_ENV} is set",
            "dense_state": "disabled",
            "reranker_state": "disabled",
        }
    try:
        import fastembed  # noqa: F401
    except Exception:
        return {
            "dense_available": False,
            "reranker_available": False,
            "reason": "fastembed not installed",
            "dense_state": "failed",
            "reranker_state": "failed",
        }
    try:
        from fastembed.rerank.cross_encoder import TextCrossEncoder  # noqa: F401
    except Exception:
        return {
            "dense_available": _dense_state == "ready",
            "reranker_available": False,
            "reason": "cross-encoder API unavailable in installed fastembed",
            "dense_state": _dense_state,
            "reranker_state": "failed",
        }
    return {
        "dense_available": _dense_state == "ready",
        "reranker_available": _cross_state == "ready",
        "reason": "fastembed",
        "dense_state": _dense_state,
        "reranker_state": _cross_state,
    }

"""One-time / offline prep: download RAG embedding + reranker models into the
project cache so Documents queries never wait on HuggingFace at request time.

Usage:
    python scripts/warmup_rag_models.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from scope.rag.embeddings import (  # noqa: E402
    rag_cache_dir,
    warmup_neural_models,
)


def main() -> int:
    cache = rag_cache_dir()
    print(f"RAG cache: {cache}")
    status = warmup_neural_models(background=False)
    print(f"dense={status['dense']}  reranker={status['reranker']}")
    ok = status["dense"] == "ready" and status["reranker"] == "ready"
    if not ok:
        print("Warmup did not fully succeed; BM25-only retrieval still works.")
        return 1
    print("RAG neural models ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

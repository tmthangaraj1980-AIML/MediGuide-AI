"""Hugging Face Spaces entry point.

The Gradio SDK runs `python app.py`. This file builds the FAISS index on first
start (if it is missing) and then serves the existing FastAPI app on port 7860.
"""
import os
from pathlib import Path

import uvicorn

ROOT = Path(__file__).resolve().parent
INDEX_FILE = ROOT / "data" / "rag_index.faiss"


def ensure_index() -> None:
    if INDEX_FILE.exists():
        return
    from backend.article_service import load_articles
    from backend.rag_service import build_index

    chunks, vectors = build_index(load_articles())
    print(f"Built FAISS index: {chunks} chunks, {vectors} vectors", flush=True)


if __name__ == "__main__":
    ensure_index()
    uvicorn.run("backend.main:app", host="0.0.0.0", port=int(os.getenv("PORT", "7860")))

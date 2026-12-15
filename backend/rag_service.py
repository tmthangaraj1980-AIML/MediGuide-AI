"""Article-scoped semantic retrieval backed by FAISS."""
import json
import re
from functools import lru_cache
from pathlib import Path

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent
INDEX_FILE = ROOT / "data" / "rag_index.faiss"
META_FILE = ROOT / "data" / "rag_chunks.json"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def make_chunks(articles: list[dict], max_chars: int = 650, overlap: int = 100) -> list[dict]:
    if not 0 <= overlap < max_chars:
        raise ValueError("overlap must be smaller than max_chars")
    chunks = []
    for article in articles:
        for section in article.get("sections", []):
            text = normalize(section.get("text", ""))
            if not text:
                continue
            start = 0
            while start < len(text):
                end = min(start + max_chars, len(text))
                # Avoid splitting a word when possible.
                if end < len(text):
                    cut = text.rfind(" ", start + max_chars // 2, end)
                    if cut > start:
                        end = cut
                passage = text[start:end].strip()
                if passage:
                    chunks.append({
                        "article_id": article["id"],
                        "article_title": article["title"],
                        "section_id": section["id"],
                        "section_heading": section.get("heading", ""),
                        "source_url": article.get("source", {}).get("url"),
                        "text": passage,
                    })
                if end == len(text):
                    break
                start = max(start + 1, end - overlap)
    return chunks


@lru_cache(maxsize=1)
def model():
    # Always use the CPU: on ZeroGPU Spaces PyTorch reports a GPU that is not
    # usable outside @spaces.GPU functions, which corrupts the embeddings.
    return SentenceTransformer(MODEL_NAME, device="cpu")


def build_index(articles: list[dict]) -> tuple[int, int]:
    chunks = make_chunks(articles)
    if not chunks:
        raise ValueError("No article text available for indexing")
    inputs = [f"{c['article_title']}: {c['section_heading']}. {c['text']}" for c in chunks]
    vectors = model().encode(inputs, batch_size=32, convert_to_numpy=True, show_progress_bar=True, normalize_embeddings=True)
    vectors = np.asarray(vectors, dtype="float32")
    index = faiss.IndexFlatIP(vectors.shape[1])
    index.add(vectors)
    INDEX_FILE.parent.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(INDEX_FILE))
    META_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    load_store.cache_clear()
    return len(chunks), index.ntotal


@lru_cache(maxsize=1)
def load_store():
    if not INDEX_FILE.exists() or not META_FILE.exists():
        raise FileNotFoundError("RAG index missing. Run: python scripts/build_rag_index.py")
    index = faiss.read_index(str(INDEX_FILE))
    chunks = json.loads(META_FILE.read_text(encoding="utf-8"))
    if index.ntotal != len(chunks):
        raise ValueError("Index and metadata counts do not match. Rebuild index.")
    return index, chunks


def retrieve(question: str, article_id: str, k: int = 3) -> list[dict]:
    index, chunks = load_store()
    ids = [i for i, chunk in enumerate(chunks) if chunk["article_id"] == article_id]
    if not ids:
        return []
    # Search ONLY within the selected article: prevents cross-article leakage.
    query = np.asarray(model().encode([question], normalize_embeddings=True), dtype="float32")[0]
    article_vectors = np.vstack([index.reconstruct(i) for i in ids]).astype("float32")
    scores = article_vectors @ query
    ranked = np.argsort(-scores)[:k]
    return [{**chunks[ids[int(j)]], "score": round(float(scores[int(j)]), 4)} for j in ranked]

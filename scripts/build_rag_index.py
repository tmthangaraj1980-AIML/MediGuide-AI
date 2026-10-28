"""Run from project root: python scripts/build_rag_index.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from backend.article_service import load_articles
from backend.rag_service import build_index

if __name__ == "__main__":
    articles = load_articles()
    chunks, vectors = build_index(articles)
    print(f"Articles: {len(articles)} | Chunks: {chunks} | FAISS vectors: {vectors}")

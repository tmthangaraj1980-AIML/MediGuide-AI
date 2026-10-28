from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .article_service import get_article, load_articles
from .models import ChatRequest, ChatResponse
from .graph_service import chat_graph

BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="MediGuide AI", version="1.0.0")
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def home():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "architecture": "article-grounded-rag", "orchestration": "langgraph"}


@app.get("/api/articles")
def list_articles():
    return [
        {"id": a["id"], "title": a["title"], "category": a["category"], "summary": a["summary"]}
        for a in load_articles()
    ]


@app.get("/api/articles/{article_id}")
def read_article(article_id: str):
    article = get_article(article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")
    return {key: value for key, value in article.items() if key != "faq"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    article = get_article(request.article_id)
    if article is None:
        raise HTTPException(status_code=404, detail="Article not found")
    try:
        result = chat_graph.invoke({"question": request.question, "article": article})
    except (FileNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="The AI providers are currently unavailable.") from exc
    source = article.get("source", {})
    return ChatResponse(
        answer=result["answer"],
        article_id=article["id"],
        source_section_id=result.get("source_section_id"),
        source_title=article["title"] if result.get("matched") else None,
        source_url=source.get("url") if result.get("matched") else None,
        provider=result.get("provider"),
        elapsed_ms=result.get("elapsed_ms"),
        matched=result.get("matched", False),
    )

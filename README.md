# MediGuide AI — Article-grounded RAG with LangGraph

Full-stack FastAPI + vanilla HTML/CSS/JS educational article reader. Sentence Transformers + FAISS retrieve passages from the **selected** MedlinePlus article. LangGraph routes retrieval → relevance check → grounded LLM generation or abstention. Groq primary, optional second Groq model, optional Gemini fallback.

## Important: keep your existing 100 articles
This release ZIP intentionally **does not contain** `data/articles.json`, FAISS files or `.env`. Do not overwrite/delete your existing project data. Back up `data/articles.json` first, then merge the code or copy your 100-article file into the new project's `data/` folder. The archive contains no real API keys.

## Setup (Windows PowerShell)
```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
# Edit .env and add GROQ_API_KEY
python scripts/build_rag_index.py
python -m uvicorn backend.main:app --reload
```
Visit http://127.0.0.1:8000 . You need to build the index only when the dataset, chunking or embeddings change. Do not run ingestion every time.

## Deployment
Build: `pip install -r requirements.txt && python scripts/build_rag_index.py`
Start: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
The deployment must have `data/articles.json` available and enough RAM for sentence-transformers + FAISS. Add `GROQ_API_KEY` as a secret environment variable. A free-tier host may not have enough resources.

## LangGraph nodes
- `retrieve`: top-5 chunks from the current article only
- `check`: relevance gate (not a factuality or completeness guarantee)
- `generate`: grounded prompt; Groq primary, Groq fallback, optional Gemini
- `abstain`: no relevant passages

**Limitation:** The article can mention a term without defining it. The assistant will abstain if retrieved passages do not provide enough evidence. No broader MedlinePlus search or independent medical verification is implemented. This is educational software, not a diagnostic or medical advice tool.

## API
- `GET /api/health`
- `GET /api/articles`
- `GET /api/articles/{id}`
- `POST /api/chat` JSON: `{"article_id":"...", "question":"..."}`
